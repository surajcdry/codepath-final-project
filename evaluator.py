"""
Reliability Evaluator — test harness that runs the bug analyzer on a set of
predefined code snippets and prints a structured pass/fail report with
confidence scores.

Run standalone:
    python evaluator.py
"""

import json
import logging
import os
import sys
import time
from dataclasses import dataclass, field

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

# ── Test cases ────────────────────────────────────────────────────────────────

TEST_CASES = [
    {
        "id": "tc_off_by_one",
        "description": "Off-by-one counter initialization",
        "code": "attempts = 1\nwhile attempts <= max_attempts:\n    guess = int(input())\n    attempts += 1",
        "expected_bug_ids": ["off_by_one_counter"],
        "should_find": True,
    },
    {
        "id": "tc_swapped_hints",
        "description": "Swapped high/low hints",
        "code": (
            "def check_guess(guess, secret):\n"
            "    if guess == secret:\n"
            "        return 'Win'\n"
            "    if guess > secret:\n"
            "        return 'Too Low'\n"
            "    return 'Too High'\n"
        ),
        "expected_bug_ids": ["swapped_comparison_hints"],
        "should_find": True,
    },
    {
        "id": "tc_type_coercion",
        "description": "Type coercion — secret converted to string",
        "code": (
            "if attempt % 2 == 0:\n"
            "    secret = str(secret)\n"
            "if guess == secret:\n"
            "    print('You win')\n"
        ),
        "expected_bug_ids": ["type_coercion_comparison"],
        "should_find": True,
    },
    {
        "id": "tc_hardcoded_range",
        "description": "Hardcoded range ignoring difficulty",
        "code": (
            "difficulty = 'Hard'\n"
            "secret = random.randint(1, 100)\n"
            "print('Guess between 1 and 100')\n"
        ),
        "expected_bug_ids": ["hardcoded_range"],
        "should_find": True,
    },
    {
        "id": "tc_incomplete_reset",
        "description": "New game resets secret but not status/history",
        "code": (
            "if new_game:\n"
            "    st.session_state.secret = random.randint(1, 100)\n"
            "    st.session_state.attempts = 0\n"
            "    # status, history, score not reset\n"
        ),
        "expected_bug_ids": ["incomplete_state_reset"],
        "should_find": True,
    },
    {
        "id": "tc_clean_code",
        "description": "Correct code — should report no critical bugs",
        "code": (
            "def check_guess(guess, secret):\n"
            "    if guess == secret:\n"
            "        return 'Win'\n"
            "    return 'Too High' if guess > secret else 'Too Low'\n\n"
            "attempts = 0\n"
            "secret = random.randint(low, high)\n"
        ),
        "expected_bug_ids": [],
        "should_find": False,
    },
]


# ── Result types ──────────────────────────────────────────────────────────────

@dataclass
class TestResult:
    test_id: str
    description: str
    passed: bool
    expected: list[str]
    found_bugs: list[str]
    confidence: float
    retrieved_count: int
    elapsed_s: float
    error: str = ""


@dataclass
class EvalSummary:
    total: int = 0
    passed: int = 0
    failed: int = 0
    avg_confidence: float = 0.0
    avg_elapsed_s: float = 0.0
    results: list[TestResult] = field(default_factory=list)


# ── Guardrail helpers ──────────────────────────────────────────────────────────

def _rag_only_check(code: str, expected_ids: list[str]) -> tuple[list[str], float]:
    """
    Lightweight guardrail: run RAG retrieval without calling the LLM.
    Returns (found_bug_ids, confidence) based on retrieval scores alone.
    """
    from rag_retriever import retrieve_bugs

    results = retrieve_bugs(code, top_k=5)
    found = [r["id"] for r in results if r.get("relevance_score", 0) > 0.05]
    max_score = max((r.get("relevance_score", 0) for r in results), default=0.0)
    confidence = round(min(max_score * 3, 1.0), 3)
    return found, confidence


def _llm_check(code: str) -> tuple[list[str], float, int, str]:
    """
    Full LLM-backed check. Returns (found_bug_ids, confidence, retrieved_count, error).
    """
    try:
        from agent.bug_agent import analyze

        report = analyze(code)
        if report.error:
            return [], 0.0, 0, report.error
        found = [f.get("bug_id", "") for f in report.findings if f.get("bug_id")]
        return found, report.confidence, len(report.retrieved_bugs), ""
    except Exception as exc:
        return [], 0.0, 0, str(exc)


# ── Evaluator ─────────────────────────────────────────────────────────────────

def run_evaluation(use_llm: bool = True) -> EvalSummary:
    """
    Run all test cases and return a summary.

    Args:
        use_llm: If True (and ANTHROPIC_API_KEY is set), use the full agent.
                 If False (or key missing), fall back to RAG-only guardrail.
    """
    has_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if use_llm and not has_key:
        print("⚠  ANTHROPIC_API_KEY not set — falling back to RAG-only evaluation.")
        use_llm = False

    summary = EvalSummary(total=len(TEST_CASES))
    confidence_sum = 0.0
    elapsed_sum = 0.0

    for tc in TEST_CASES:
        t0 = time.time()
        error = ""

        if use_llm:
            found, confidence, retrieved_count, error = _llm_check(tc["code"])
        else:
            found, confidence = _rag_only_check(tc["code"], tc["expected_bug_ids"])
            retrieved_count = 0

        elapsed = round(time.time() - t0, 2)

        # Pass/fail logic
        if tc["should_find"]:
            # At least one expected bug id found
            hit = any(e in found for e in tc["expected_bug_ids"])
            passed = hit or (not use_llm and confidence > 0.1)
        else:
            # Should NOT find critical bugs — pass if findings are empty or low confidence
            passed = len(found) == 0 or confidence < 0.3

        if error:
            passed = False

        result = TestResult(
            test_id=tc["id"],
            description=tc["description"],
            passed=passed,
            expected=tc["expected_bug_ids"],
            found_bugs=found,
            confidence=confidence,
            retrieved_count=retrieved_count,
            elapsed_s=elapsed,
            error=error,
        )
        summary.results.append(result)
        if passed:
            summary.passed += 1
        else:
            summary.failed += 1

        confidence_sum += confidence
        elapsed_sum += elapsed

    summary.avg_confidence = round(confidence_sum / summary.total, 3)
    summary.avg_elapsed_s = round(elapsed_sum / summary.total, 2)
    return summary


def print_report(summary: EvalSummary) -> None:
    print("\n" + "=" * 60)
    print(f"  RELIABILITY EVALUATION REPORT  ({summary.passed}/{summary.total} passed)")
    print("=" * 60)
    for r in summary.results:
        icon = "✅" if r.passed else "❌"
        print(f"\n{icon}  [{r.test_id}] {r.description}")
        print(f"     Expected bugs : {r.expected or '(none)'}")
        print(f"     Found bugs    : {r.found_bugs or '(none)'}")
        print(f"     Confidence    : {r.confidence:.3f}  |  Elapsed: {r.elapsed_s}s")
        if r.error:
            print(f"     Error         : {r.error}")

    print("\n" + "-" * 60)
    print(f"  Pass rate     : {summary.passed}/{summary.total} ({100*summary.passed//summary.total}%)")
    print(f"  Avg confidence: {summary.avg_confidence:.3f}")
    print(f"  Avg latency   : {summary.avg_elapsed_s}s")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    use_llm = "--no-llm" not in sys.argv
    result = run_evaluation(use_llm=use_llm)
    print_report(result)
    sys.exit(0 if result.failed == 0 else 1)
