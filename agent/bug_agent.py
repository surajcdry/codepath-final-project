"""
Agentic Bug Analyzer — uses Claude with tool use for multi-step reasoning:
  1. retrieve_similar_bugs  → RAG lookup
  2. analyze_code           → identify specific issues
  3. generate_fix           → propose corrected code

Returns a structured BugReport with confidence score.
"""

import json
import logging
import os
import time
from dataclasses import dataclass, field

import anthropic

from rag_retriever import retrieve_bugs

logger = logging.getLogger(__name__)

MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 2048


# ── Tool definitions ────────────────────────────────────────────────────────

TOOLS: list[dict] = [
    {
        "name": "retrieve_similar_bugs",
        "description": (
            "Search the game-bug knowledge base for entries similar to the "
            "given query. Returns a list of known bug patterns with descriptions "
            "and fixes. Always call this first to ground the analysis in known patterns."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A natural-language description of the suspected bug or the code snippet to search against.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "analyze_code",
        "description": (
            "Analyze a Python code snippet for bugs. Given the code and a list "
            "of known-bug patterns, return a JSON list of findings: "
            "[{bug_id, title, line_hint, severity, explanation}]. "
            "severity is 'high', 'medium', or 'low'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "The Python code to analyze."},
                "known_patterns": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "List of known-bug entries returned by retrieve_similar_bugs.",
                },
            },
            "required": ["code", "known_patterns"],
        },
    },
    {
        "name": "generate_fix",
        "description": (
            "Given a list of bug findings and the original code, produce a "
            "corrected version of the code with inline comments marking each fix. "
            "Also return a confidence score (0.0–1.0) for the overall diagnosis."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "original_code": {"type": "string"},
                "findings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Bug findings from analyze_code.",
                },
            },
            "required": ["original_code", "findings"],
        },
    },
]


# ── Tool execution (local Python) ────────────────────────────────────────────

def _execute_tool(name: str, tool_input: dict) -> str:
    if name == "retrieve_similar_bugs":
        results = retrieve_bugs(tool_input["query"], top_k=4)
        return json.dumps(results, indent=2)

    if name == "analyze_code":
        # The model does the analysis; we just echo the inputs back structured
        # so the next model turn can produce findings properly.
        return json.dumps({
            "status": "ready",
            "code_length": len(tool_input.get("code", "")),
            "patterns_provided": len(tool_input.get("known_patterns", [])),
            "instruction": (
                "Analyze the code against the provided patterns. "
                "Return a JSON array of findings."
            ),
        })

    if name == "generate_fix":
        return json.dumps({
            "status": "ready",
            "findings_count": len(tool_input.get("findings", [])),
            "instruction": (
                "Generate the fixed code and a confidence score (0.0-1.0). "
                "Return JSON: {fixed_code: str, confidence: float, summary: str}"
            ),
        })

    return json.dumps({"error": f"Unknown tool: {name}"})


# ── Result dataclass ─────────────────────────────────────────────────────────

@dataclass
class BugReport:
    findings: list[dict] = field(default_factory=list)
    fixed_code: str = ""
    confidence: float = 0.0
    summary: str = ""
    retrieved_bugs: list[dict] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    error: str = ""


# ── Agent loop ────────────────────────────────────────────────────────────────

def analyze(code: str) -> BugReport:
    """Run the agentic bug analysis pipeline on the given Python code."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return BugReport(error="ANTHROPIC_API_KEY not set.")

    client = anthropic.Anthropic(api_key=api_key)
    report = BugReport()

    system = (
        "You are an expert game-code bug analyzer. "
        "You have access to tools: retrieve_similar_bugs, analyze_code, generate_fix. "
        "Follow this exact order:\n"
        "1. Call retrieve_similar_bugs with a query describing what you see in the code.\n"
        "2. Call analyze_code with the original code and the retrieved patterns.\n"
        "3. Call generate_fix with the original code and your findings.\n"
        "Be precise. Always complete all three steps."
    )

    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                f"Analyze this Python game code for bugs:\n\n```python\n{code}\n```\n\n"
                "Use all three tools in sequence and produce a complete bug report."
            ),
        }
    ]

    max_turns = 8
    for turn in range(max_turns):
        logger.info("Agent turn %d", turn + 1)
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system,
            tools=TOOLS,
            messages=messages,
        )

        # Append assistant response
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Extract final text answer
            for block in response.content:
                if hasattr(block, "text"):
                    report.summary = block.text
                    report.steps.append(f"Final answer: {block.text[:120]}...")
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    report.steps.append(f"Tool call: {block.name}({list(block.input.keys())})")
                    logger.info("Executing tool: %s", block.name)

                    result_str = _execute_tool(block.name, block.input)

                    # Side-effects: capture retrieved bugs
                    if block.name == "retrieve_similar_bugs":
                        try:
                            report.retrieved_bugs = json.loads(result_str)
                        except json.JSONDecodeError:
                            pass

                    # Side-effects: parse findings / fix from the model's structured output
                    if block.name == "analyze_code":
                        # The model will produce findings in the next assistant turn
                        pass

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            messages.append({"role": "user", "content": tool_results})
        else:
            break

    # --- Parse findings and fix from assistant messages ---
    _extract_structured_output(messages, report)

    return report


def _extract_structured_output(messages: list[dict], report: BugReport) -> None:
    """Walk assistant messages to pull out JSON findings and fix blocks."""
    for msg in messages:
        if msg.get("role") != "assistant":
            continue
        content = msg.get("content", [])
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for block in content:
            if not isinstance(block, dict):
                # Might be an SDK object
                text = getattr(block, "text", None)
                if text is None:
                    continue
            else:
                text = block.get("text", "")
            if not text:
                continue

            # Try to extract JSON arrays (findings)
            if not report.findings:
                import re
                arr_match = re.search(r"\[\s*\{.*?\}\s*\]", text, re.DOTALL)
                if arr_match:
                    try:
                        report.findings = json.loads(arr_match.group())
                    except json.JSONDecodeError:
                        pass

            # Try to extract fixed_code / confidence JSON object
            if not report.fixed_code:
                import re
                obj_match = re.search(r"\{[^{}]*\"fixed_code\"[^{}]*\}", text, re.DOTALL)
                if obj_match:
                    try:
                        obj = json.loads(obj_match.group())
                        report.fixed_code = obj.get("fixed_code", "")
                        report.confidence = float(obj.get("confidence", 0.0))
                        if not report.summary:
                            report.summary = obj.get("summary", "")
                    except (json.JSONDecodeError, ValueError):
                        pass
