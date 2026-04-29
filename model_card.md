# Model Card — AI Game Bug Investigator

## Base Project

**Module 1 — Game Glitch Investigator**
A Streamlit number-guessing game intentionally shipped with 8 bugs (off-by-one counters, swapped hints, type-coercion errors, hardcoded difficulty ranges, broken state management). The Module 1 goal was to identify and fix each bug, then refactor logic into a testable module (`logic_utils.py`).

---

## Model Used

| Property | Value |
|---|---|
| Provider | Anthropic |
| Model ID | `claude-haiku-4-5-20251001` |
| Access | Anthropic API (key required) |
| Context window | 200k tokens |
| Intended use | Code analysis, bug detection, fix generation |

**Why Haiku?** Fast response times (~3–8s per analysis), low cost, and sufficient reasoning capability for structured code review tasks. The agentic loop uses tool-calling with three steps, which Haiku handles reliably.

---

## System Capabilities

| Capability | Implementation |
|---|---|
| Retrieval-Augmented Generation (RAG) | TF-IDF cosine similarity over 12 curated bug patterns |
| Agentic Workflow | Claude + 3 tools: `retrieve_similar_bugs`, `analyze_code`, `generate_fix` |
| Reliability Testing | 6 predefined test cases, pass/fail + confidence scores |
| Guardrails | RAG-only fallback if no API key; input validation; structured logging |

---

## Intended Use

- Educational: help students understand common Python/game-logic bugs
- Code review assistance: paste a snippet, get structured bug analysis
- Demonstration: show how RAG + agentic tool-use work together in practice

## Out-of-Scope Use

- Production security auditing — this system is not trained on security vulnerability patterns
- Non-Python code — the knowledge base and prompts assume Python/Streamlit
- Sensitive code review — do not paste credentials, API keys, or private business logic

---

## Limitations and Biases

**Knowledge base bias:** The 12 bug patterns were hand-curated from the Module 1 project. The system will under-detect bugs outside these categories (concurrency bugs, memory leaks, SQL injection, etc.).

**RAG false positives:** TF-IDF keyword matching can surface irrelevant patterns when code shares vocabulary with unrelated bugs (demonstrated in `tc_clean_code` test case — 83% pass rate, not 100%).

**LLM hallucination:** Claude may generate plausible-sounding bug explanations that don't correspond to actual errors in the code. Always review AI suggestions manually.

**No execution:** The system reads code as text; it cannot run the code and observe runtime behavior.

---

## Misuse Prevention

- The system only accepts code input — it will not browse the web or execute commands
- API keys are passed per-session and never stored in the codebase
- All tool calls are local Python functions — no external network calls from tools
- Logging records every analysis for audit purposes

---

## Testing Results

**Unit tests:** 21/21 passing (`pytest tests/ -v`)

**Reliability evaluation (RAG-only mode):**
- Pass rate: 5/6 (83%)
- Average confidence: 0.953
- Average latency: <0.1s

**Known failure:** `tc_clean_code` — clean code triggers false-positive retrievals due to shared vocabulary. This is a known RAG precision limitation; full LLM mode is expected to perform better (the model can distinguish retrieval relevance from actual bugs).

**What surprised me:** The RAG retriever achieves high recall (finds the right bug category in all 5 positive cases) but poor precision on the negative case. This matches documented TF-IDF behavior — it is good at finding needles, bad at confirming an empty haystack.

---

## AI Collaboration Notes

**Helpful instance:** When designing the agentic tool schema, Claude suggested making `analyze_code` return a JSON array of `{bug_id, title, line_hint, severity, explanation}` objects rather than freeform text. This structured output made downstream parsing in `_extract_structured_output` deterministic and testable — a genuinely better design than my original freeform string approach.

**Flawed suggestion:** Claude initially suggested using `cosine_similarity` from `sklearn` for the RAG retriever. While correct, this would have added a heavy ML dependency (numpy + scipy + sklearn) just for a dot product. I replaced this with a pure-Python TF-IDF implementation that has no external dependencies beyond the standard library — smaller footprint, faster cold start, and still numerically equivalent for this use case.

---

## Reflection

Building this project taught me that **the gap between "AI works in demos" and "AI works reliably" is entirely in the evaluation layer**. Adding a 6-case test harness immediately surfaced the false-positive problem — something I would never have noticed from manual testing. The most valuable 50 lines in this codebase are `evaluator.py`, not the LLM integration.

I also learned that RAG and agentic reasoning are not substitutes — RAG grounds the LLM in curated facts and reduces hallucination, while the agent provides multi-step reasoning that RAG alone cannot do. The combination is meaningfully stronger than either alone.

As an AI engineer, this project demonstrated I can move from prototype (Module 1) to production-ready system: modular code, clear separation of concerns, a test harness, and honest documentation of where the system falls short.
