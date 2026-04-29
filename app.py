import logging
import os
import random
import time

import streamlit as st

from logic_utils import check_guess, get_range_for_difficulty, parse_guess, update_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

st.set_page_config(page_title="AI Game Bug Investigator", page_icon="🎮", layout="wide")

st.title("🎮 AI Game Bug Investigator")
st.caption("Module 1 extended — RAG retrieval + agentic bug analysis + reliability testing")

tab_play, tab_analyze, tab_evaluate = st.tabs(
    ["▶️  Play the Game", "🔍  AI Bug Analyzer", "📊  Reliability Evaluator"]
)


# ══════════════════════════════════════════════════════════
# TAB 1 — Original Number Guessing Game
# ══════════════════════════════════════════════════════════

with tab_play:
    st.header("Number Guessing Game")
    st.write("The original game from Module 1 — fully debugged and playable.")

    difficulty = st.selectbox("Difficulty", ["Easy", "Normal", "Hard"], index=1, key="play_difficulty")
    attempt_limit_map = {"Easy": 6, "Normal": 8, "Hard": 5}
    attempt_limit = attempt_limit_map[difficulty]
    low, high = get_range_for_difficulty(difficulty)

    col_info1, col_info2 = st.columns(2)
    col_info1.metric("Range", f"{low} – {high}")
    col_info2.metric("Attempts allowed", attempt_limit)

    if "secret" not in st.session_state:
        st.session_state.secret = random.randint(low, high)
    if "attempts" not in st.session_state:
        st.session_state.attempts = 0
    if "score" not in st.session_state:
        st.session_state.score = 0
    if "status" not in st.session_state:
        st.session_state.status = "playing"
    if "history" not in st.session_state:
        st.session_state.history = []

    with st.expander("🛠 Developer Debug Info"):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts:", st.session_state.attempts)
        st.write("Score:", st.session_state.score)
        st.write("History:", st.session_state.history)

    raw_guess = st.text_input(
        f"Guess a number between {low} and {high}:",
        key=f"guess_input_{difficulty}",
    )
    st.info(f"Attempts left: {attempt_limit - st.session_state.attempts}")

    def get_message(outcome: str) -> str:
        return {"Win": "🎉 Correct!", "Too Low": "📈 Go HIGHER!", "Too High": "📉 Go LOWER!"}.get(outcome, "")

    col1, col2, col3 = st.columns(3)
    submit = col1.button("Submit Guess 🚀")
    new_game = col2.button("New Game 🔁")
    show_hint = col3.checkbox("Show hint", value=True)

    if new_game:
        st.session_state.attempts = 0
        st.session_state.secret = random.randint(low, high)
        st.session_state.status = "playing"
        st.session_state.history = []
        st.session_state.score = 0
        st.success("New game started.")
        logger.info("New game started. difficulty=%s range=%d-%d", difficulty, low, high)
        st.rerun()

    if st.session_state.status != "playing":
        if st.session_state.status == "won":
            st.success("🏆 You already won! Start a new game to play again.")
        else:
            st.error("💀 Game over. Start a new game to try again.")
        st.stop()

    if submit:
        st.session_state.attempts += 1
        ok, guess_int, err = parse_guess(raw_guess)
        logger.info("Guess submitted: raw=%r ok=%s val=%s", raw_guess, ok, guess_int)

        if not ok:
            st.session_state.history.append(raw_guess)
            st.error(err)
        else:
            st.session_state.history.append(guess_int)
            secret = st.session_state.secret
            outcome = check_guess(guess_int, secret)
            message = get_message(outcome)
            if show_hint:
                st.warning(message)

            st.session_state.score = update_score(
                current_score=st.session_state.score,
                outcome=outcome,
                attempt_number=st.session_state.attempts,
            )

            if outcome == "Win":
                st.balloons()
                st.session_state.status = "won"
                st.success(f"🎉 You won! Secret was {secret}. Final score: {st.session_state.score}")
                logger.info("Player won. secret=%d attempts=%d score=%d", secret, st.session_state.attempts, st.session_state.score)
            elif st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(f"Out of attempts! Secret was {secret}. Score: {st.session_state.score}")
                logger.info("Player lost. secret=%d attempts=%d", secret, st.session_state.attempts)

    st.divider()
    st.caption("Built from Module 1 — Game Glitch Investigator.")


# ══════════════════════════════════════════════════════════
# TAB 2 — AI Bug Analyzer (RAG + Agent)
# ══════════════════════════════════════════════════════════

with tab_analyze:
    st.header("AI Bug Analyzer")
    st.write(
        "Paste any Python game code below. The system will:\n"
        "1. **Retrieve** similar known bugs from the knowledge base (RAG)\n"
        "2. **Analyze** the code using a Claude agent with tool-calling\n"
        "3. **Generate** a fix with a confidence score"
    )

    EXAMPLE_SNIPPETS = {
        "Select an example…": "",
        "Off-by-one counter": (
            "# Bug: attempts starts at 1 instead of 0\n"
            "attempts = 1\n"
            "max_attempts = 5\n\n"
            "while attempts <= max_attempts:\n"
            "    guess = int(input('Your guess: '))\n"
            "    attempts += 1\n"
            "print('Out of attempts!')\n"
        ),
        "Swapped high/low hints": (
            "def check_guess(guess, secret):\n"
            "    if guess == secret:\n"
            "        return 'Win'\n"
            "    if guess > secret:\n"
            "        return 'Too Low'   # BUG: should be Too High\n"
            "    return 'Too High'      # BUG: should be Too Low\n"
        ),
        "Type coercion bug": (
            "secret = 42\n"
            "for attempt in range(1, 6):\n"
            "    if attempt % 2 == 0:\n"
            "        secret = str(secret)  # BUG: converts to string on even attempts\n"
            "    guess = int(input('Guess: '))\n"
            "    if guess == secret:\n"
            "        print('Win!')\n"
        ),
        "Hardcoded range": (
            "difficulty = 'Hard'\n"
            "# BUG: always uses 1-100 regardless of difficulty\n"
            "secret = random.randint(1, 100)\n"
            "print('Guess a number between 1 and 100')\n"
        ),
        "Incomplete game reset": (
            "if new_game_clicked:\n"
            "    st.session_state.secret = random.randint(1, 100)\n"
            "    st.session_state.attempts = 0\n"
            "    # BUG: status, history, score not reset\n"
        ),
    }

    selected_example = st.selectbox("Load example snippet:", list(EXAMPLE_SNIPPETS.keys()), key="example_select")
    default_code = EXAMPLE_SNIPPETS[selected_example]

    code_input = st.text_area(
        "Paste your code here:",
        value=default_code,
        height=220,
        key="analyze_code_input",
        placeholder="# paste Python game code...",
    )

    api_key_input = st.text_input(
        "Anthropic API Key (or set ANTHROPIC_API_KEY env var):",
        type="password",
        value=os.environ.get("ANTHROPIC_API_KEY", ""),
        key="api_key_input",
    )

    col_rag, col_full = st.columns(2)
    run_rag = col_rag.button("🗂 RAG Retrieval Only", key="run_rag")
    run_full = col_full.button("🤖 Full AI Analysis (RAG + Agent)", key="run_full")

    # ── RAG-only path ────────────────────────────────────────────────────────
    if run_rag:
        if not code_input.strip():
            st.warning("Please enter or select some code first.")
        else:
            logger.info("RAG-only analysis triggered. code_len=%d", len(code_input))
            with st.spinner("Searching knowledge base…"):
                from rag_retriever import retrieve_bugs
                results = retrieve_bugs(code_input, top_k=4)

            st.subheader("📚 Retrieved Bug Patterns")
            if not results:
                st.info("No matching patterns found in the knowledge base.")
            else:
                for r in results:
                    with st.expander(f"**{r['title']}** — relevance: {r.get('relevance_score', 0):.3f}"):
                        st.write(f"**Category:** {r['category']}")
                        st.write(f"**Description:** {r['description']}")
                        st.code(r["pattern"], language="python")
                        st.success(f"**Fix:** {r['fix']}")

    # ── Full AI agent path ────────────────────────────────────────────────────
    if run_full:
        if not code_input.strip():
            st.warning("Please enter or select some code first.")
        elif not api_key_input.strip():
            st.warning("Please provide an Anthropic API key.")
        else:
            os.environ["ANTHROPIC_API_KEY"] = api_key_input.strip()
            logger.info("Full AI analysis triggered. code_len=%d", len(code_input))

            with st.spinner("Running agentic analysis (RAG → analyze → fix)…"):
                from agent.bug_agent import analyze
                t0 = time.time()
                report = analyze(code_input)
                elapsed = round(time.time() - t0, 1)

            if report.error:
                st.error(f"Agent error: {report.error}")
                logger.error("Agent error: %s", report.error)
            else:
                logger.info(
                    "Analysis complete. findings=%d confidence=%.2f elapsed=%.1fs",
                    len(report.findings), report.confidence, elapsed,
                )

                col_a, col_b, col_c = st.columns(3)
                col_a.metric("Bugs Found", len(report.findings))
                col_b.metric("Confidence", f"{report.confidence:.0%}")
                col_c.metric("Analysis Time", f"{elapsed}s")

                if report.retrieved_bugs:
                    st.subheader("📚 RAG — Retrieved Bug Patterns")
                    for r in report.retrieved_bugs:
                        with st.expander(f"{r['title']} (score: {r.get('relevance_score', '—')})"):
                            st.write(r["description"])
                            st.code(r["pattern"], language="python")
                            st.success(f"Fix: {r['fix']}")

                if report.steps:
                    st.subheader("🔄 Agent Reasoning Steps")
                    for i, step in enumerate(report.steps, 1):
                        st.write(f"`Step {i}:` {step}")

                if report.findings:
                    st.subheader("🐛 Bug Findings")
                    for f in report.findings:
                        sev = f.get("severity", "medium")
                        color = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(sev, "⚪")
                        with st.expander(f"{color} **{f.get('title', f.get('bug_id', 'Bug'))}**"):
                            st.write(f"**Severity:** {sev}")
                            if f.get("line_hint"):
                                st.write(f"**Line hint:** {f['line_hint']}")
                            st.write(f.get("explanation", ""))
                else:
                    st.info("No specific bug findings extracted. See the summary below.")

                if report.fixed_code:
                    st.subheader("✅ Suggested Fix")
                    st.code(report.fixed_code, language="python")

                if report.summary:
                    st.subheader("📝 Agent Summary")
                    st.write(report.summary)


# ══════════════════════════════════════════════════════════
# TAB 3 — Reliability Evaluator
# ══════════════════════════════════════════════════════════

with tab_evaluate:
    st.header("Reliability Evaluator")
    st.write(
        "Runs the bug analyzer against **6 predefined test cases** and reports "
        "pass/fail, confidence scores, and latency."
    )
    st.info(
        "RAG-only mode is fast and free — no API key needed. "
        "Full LLM mode uses Claude and requires an API key."
    )

    eval_api_key = st.text_input(
        "Anthropic API Key (leave blank for RAG-only mode):",
        type="password",
        value=os.environ.get("ANTHROPIC_API_KEY", ""),
        key="eval_api_key",
    )

    run_eval = st.button("▶️  Run Evaluation", key="run_eval")

    if run_eval:
        use_llm = bool(eval_api_key.strip())
        if use_llm:
            os.environ["ANTHROPIC_API_KEY"] = eval_api_key.strip()
        mode_label = "Full LLM (Claude)" if use_llm else "RAG-only (no API key)"

        logger.info("Evaluation started. mode=%s", mode_label)
        with st.spinner(f"Running evaluation — {mode_label}…"):
            from evaluator import run_evaluation
            t0 = time.time()
            summary = run_evaluation(use_llm=use_llm)
            total_time = round(time.time() - t0, 1)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Tests Passed", f"{summary.passed}/{summary.total}")
        col2.metric("Pass Rate", f"{100*summary.passed//summary.total}%")
        col3.metric("Avg Confidence", f"{summary.avg_confidence:.2f}")
        col4.metric("Total Time", f"{total_time}s")

        st.subheader("Test Case Results")
        for r in summary.results:
            icon = "✅" if r.passed else "❌"
            with st.expander(f"{icon} [{r.test_id}] {r.description}"):
                col_a, col_b = st.columns(2)
                col_a.write(f"**Expected bugs:** {r.expected or '(none)'}")
                col_b.write(f"**Found bugs:** {r.found_bugs or '(none)'}")
                st.write(f"**Confidence:** {r.confidence:.3f} | **Elapsed:** {r.elapsed_s}s")
                if r.error:
                    st.error(f"Error: {r.error}")

        logger.info(
            "Evaluation complete. passed=%d/%d avg_confidence=%.2f",
            summary.passed, summary.total, summary.avg_confidence,
        )
