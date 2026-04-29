# 🎮 AI Game Bug Investigator

> **CodePath AI110 — Final Project**
> Extended from Module 1: Game Glitch Investigator

---

## 🖼 Walkthrough

### Tab 1 — Play the Game
![Play the Game](assets/screenshot_play.png)

### Tab 2 — AI Bug Analyzer (RAG retrieval)
![RAG Retrieval](assets/screenshot_rag.png)

### Tab 2 — AI Bug Analyzer (full agent analysis)
![AI Agent Analysis](assets/screenshot_agent.png)

### Tab 3 — Reliability Evaluator
![Reliability Evaluator](assets/screenshot_evaluator.png)

---

## 🗂 Base Project

**Module 1 — Game Glitch Investigator**

A Streamlit number-guessing game intentionally shipped with 8 bugs: off-by-one counters, swapped directional hints, type-coercion errors in comparisons, hardcoded difficulty ranges, and broken state management on New Game. The Module 1 goal was to identify all bugs, fix them, and refactor the game logic into a separately-testable module (`logic_utils.py`).

---

## 🚀 What This Project Does

This final project extends the Module 1 game into a **three-tab applied AI system**:

| Tab | What It Does |
|---|---|
| ▶️ Play the Game | The fully debugged number-guessing game from Module 1 |
| 🔍 AI Bug Analyzer | Paste any Python game code; the system retrieves similar bugs via RAG and runs a Claude agent to diagnose and suggest fixes |
| 📊 Reliability Evaluator | Runs 6 predefined test cases against the analyzer and reports pass/fail, confidence scores, and latency |

The system solves a real problem: **helping students and developers quickly identify common game-logic bugs** by grounding AI analysis in a curated knowledge base, rather than relying on pure LLM guessing.

---

## 🏗 Architecture Overview

```mermaid
flowchart TD
    User(["👤 User"])

    subgraph AppLayer["Streamlit App (app.py)"]
        Tab1["▶️ Play the Game"]
        Tab2["🔍 AI Bug Analyzer"]
        Tab3["📊 Reliability Evaluator"]
    end

    subgraph RAGLayer["RAG Retrieval (rag_retriever.py)"]
        KB[("📚 Bug Knowledge Base\n12 patterns · bugs.json")]
        TFIDF["TF-IDF Cosine Similarity"]
    end

    subgraph AgentLayer["Agentic Workflow (agent/bug_agent.py)"]
        Claude["🤖 Claude Haiku"]
        T1["Tool 1: retrieve_similar_bugs"]
        T2["Tool 2: analyze_code"]
        T3["Tool 3: generate_fix"]
    end

    subgraph EvalLayer["Reliability Evaluator (evaluator.py)"]
        TC["6 Test Cases"]
        Guard["RAG-only fallback\n(no API key needed)"]
        Report["Pass/Fail + Confidence"]
    end

    User -->|"paste code"| Tab2
    Tab2 -->|"query"| TFIDF
    TFIDF <-->|"search"| KB
    TFIDF -->|"top-k results"| T1
    T1 --> Claude
    Claude -->|"tool calls"| T2
    T2 --> Claude
    Claude -->|"tool calls"| T3
    T3 -->|"BugReport"| Tab2
    Tab3 --> TC
    TC --> Guard
    Guard -->|"RAG path"| TFIDF
    Guard -->|"LLM path"| Claude
    TC --> Report
    Tab2 -->|"report"| User
```

**Data flow:**
1. User pastes code → RAG retriever runs TF-IDF cosine similarity against 12 curated bug patterns
2. Retrieved patterns feed Claude as grounding context via `retrieve_similar_bugs` tool
3. Claude calls `analyze_code` → produces structured findings `[{bug_id, title, severity}]`
4. Claude calls `generate_fix` → produces corrected code + confidence score (0–1)
5. Evaluator runs all steps on 6 test cases and prints a structured report

**Human-in-the-loop:** The system always shows retrieved patterns alongside AI findings so users can verify the reasoning chain. The confidence score signals when to trust vs. review manually.

See [`assets/architecture.md`](assets/architecture.md) for the exportable Mermaid source.

---

## ⚙️ Setup Instructions

### Prerequisites
- Python 3.11+
- An Anthropic API key (free tier works; get one at https://console.anthropic.com)

### Steps

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/codepath-final-project.git
cd codepath-final-project

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key
export ANTHROPIC_API_KEY=sk-ant-...   # Windows: set ANTHROPIC_API_KEY=sk-ant-...

# 5. Run the app
streamlit run app.py

# 6. Run unit tests
pytest tests/ -v

# 7. Run the reliability evaluator (terminal, no API key needed)
python evaluator.py --no-llm
```

The app opens at `http://localhost:8501`.

---

## 🖼 Sample Interactions

### Interaction 0 — Play the Game (Tab 1)

Guess a number between 1–100. Hints and score update correctly after every fix from Module 1.

![Play tab screenshot](assets/screenshot_play.png)

---

### Interaction 1 — RAG Retrieval Only

**Input code:**
```python
def check_guess(guess, secret):
    if guess == secret:
        return 'Win'
    if guess > secret:
        return 'Too Low'   # swapped
    return 'Too High'      # swapped
```

**RAG Output (top result):**
```
Swapped High/Low Hints — relevance: 0.847
Category: Logic Error
Description: The directional hints for 'Too High' and 'Too Low' are reversed.
Pattern:  if guess > secret: return 'Too Low'
Fix: Ensure guess > secret maps to 'Too High' and guess < secret to 'Too Low'.
```

![RAG retrieval screenshot](assets/screenshot_rag.png)

---

### Interaction 2 — Full AI Analysis (RAG + Agent)

**Input code:**
```python
attempts = 1
max_attempts = 5
while attempts <= max_attempts:
    guess = int(input())
    attempts += 1
```

**Agent Output:**
- Bugs Found: 1 · Confidence: 87% · Analysis Time: ~5s
- Finding: **Off-by-One Counter Initialization** (severity: high)
  - `attempts = 1` consumes the first attempt slot before any guess is made
- Suggested Fix:
  ```python
  attempts = 0   # fixed: start at 0
  max_attempts = 5
  while attempts < max_attempts:
      guess = int(input())
      attempts += 1
  ```

![Full AI analysis screenshot](assets/screenshot_agent.png)

---

### Interaction 3 — Reliability Evaluator

**Command:** `python evaluator.py --no-llm`

**Output:**
```
RELIABILITY EVALUATION REPORT  (5/6 passed)

✅ [tc_off_by_one]      Off-by-one counter initialization    confidence: 1.000
✅ [tc_swapped_hints]   Swapped high/low hints               confidence: 1.000
✅ [tc_type_coercion]   Type coercion — secret to string     confidence: 0.718
✅ [tc_hardcoded_range] Hardcoded range ignoring difficulty   confidence: 1.000
✅ [tc_incomplete_reset] New game resets secret but not all   confidence: 1.000
❌ [tc_clean_code]      Correct code — should report none    confidence: 1.000

Pass rate: 5/6 (83%) · Avg confidence: 0.953 · Avg latency: 0.0s
```

The one failure (`tc_clean_code`) is expected — TF-IDF keyword matching generates false positives on clean code that shares vocabulary with bug patterns. Full LLM mode resolves this.

![Evaluator screenshot](assets/screenshot_evaluator.png)

---

## 🧠 Design Decisions

| Decision | Rationale | Trade-off |
|---|---|---|
| TF-IDF for RAG (no embeddings) | Zero external ML dependencies, fast cold start, reproducible | Lower semantic accuracy than dense embeddings; misses paraphrased bugs |
| Claude Haiku (not Sonnet/Opus) | 3–8x faster, lower cost, sufficient for structured code review | May miss subtle multi-file bugs; less capable on ambiguous code |
| 3-tool agent (retrieve → analyze → fix) | Each step is independently testable; tool results are loggable | More API round trips vs. single-prompt approach |
| RAG-only fallback in evaluator | Lets the evaluator run without an API key (demo-able in class) | RAG-only has lower precision; false positive on clean code |
| conftest.py for pytest path | No need to set PYTHONPATH manually | One extra file in root |

---

## 🧪 Testing Summary

**Unit tests:** `pytest tests/ -v` — **21/21 passed**
Covers all four logic functions: `check_guess`, `parse_guess`, `update_score`, `get_range_for_difficulty`. Edge cases include negative numbers, decimals, very large values, boundary guesses, score floor, and difficulty-range fallback.

**Reliability evaluation:** `python evaluator.py --no-llm` — **5/6 (83%) passed**
- The system correctly identified the target bug category in all 5 positive test cases
- The one failure (`tc_clean_code`) is a known precision limitation of TF-IDF retrieval
- Average confidence score: **0.953**; average latency: **<0.1s** (RAG-only)

**What worked:** Recall is excellent — RAG finds the right bug in every case where a bug exists.
**What didn't:** Precision on negative examples is poor — TF-IDF cannot confirm "no bug here."
**What I learned:** Evaluation is the most valuable part of the system. Adding the test harness immediately surfaced the false-positive problem, which manual testing would have never caught.

---

## 🔍 Reflection and Ethics

**Limitations and biases:** The 12-pattern knowledge base was curated from a single project. The system will under-detect any bug category not represented (security vulnerabilities, concurrency issues, memory leaks). The LLM may hallucinate plausible-sounding diagnoses for patterns it has not seen.

**Misuse potential:** The system reads code text — it cannot execute code or exfiltrate data. The primary misuse risk is over-reliance: a student might accept AI-generated bug reports without manual review. The confidence score and "retrieved patterns" display are designed to encourage skepticism.

**AI collaboration — helpful instance:** Claude suggested structuring `analyze_code` output as a typed JSON array `[{bug_id, severity, line_hint, explanation}]` rather than freeform text. This made downstream parsing deterministic and testable.

**AI collaboration — flawed suggestion:** Claude recommended using `sklearn.metrics.pairwise.cosine_similarity` for the RAG retriever. This imports numpy, scipy, and sklearn for a single dot product — 300 MB of dependencies for 10 lines of math. I replaced it with a pure-Python TF-IDF implementation that has zero extra dependencies and is numerically identical for this use case.

---

## 📁 Repository Structure

```
codepath-final-project/
├── app.py                    # Streamlit app — 3 tabs
├── logic_utils.py            # Original game logic (Module 1)
├── rag_retriever.py          # TF-IDF RAG retriever
├── evaluator.py              # Reliability test harness
├── conftest.py               # pytest path config
├── requirements.txt
├── agent/
│   ├── __init__.py
│   └── bug_agent.py          # Claude agent with tool use
├── knowledge_base/
│   └── bugs.json             # 12 curated bug patterns
├── tests/
│   └── test_game_logic.py    # 21 unit tests
├── assets/
│   ├── architecture.md       # Mermaid source
│   ├── screenshot_rag.png    # Walkthrough screenshots
│   ├── screenshot_agent.png
│   └── screenshot_evaluator.png
├── model_card.md             # Model card + reflection
└── README.md
```

---

## 👤 Portfolio Note

This project demonstrates I can extend a simple prototype into a production-ready applied AI system: modular architecture, RAG-backed retrieval, agentic multi-step reasoning with tool-calling, structured reliability testing, and honest documentation of limitations. Every component is independently testable and the system degrades gracefully (RAG-only fallback) when external dependencies are unavailable.
