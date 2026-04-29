# System Architecture — AI Game Bug Investigator

Export this Mermaid diagram from https://mermaid.live and save as `architecture.png` in this folder.

```mermaid
flowchart TD
    User(["👤 User"])

    subgraph AppLayer["Streamlit App (app.py)"]
        Tab1["▶️ Play the Game\nNumber guessing game"]
        Tab2["🔍 AI Bug Analyzer"]
        Tab3["📊 Reliability Evaluator"]
    end

    subgraph RAGLayer["RAG Retrieval (rag_retriever.py)"]
        KB[("📚 Bug Knowledge Base\nknowledge_base/bugs.json\n12 bug patterns")]
        TFIDF["TF-IDF Cosine Similarity\nretriever"]
    end

    subgraph AgentLayer["Agentic Workflow (agent/bug_agent.py)"]
        Claude["🤖 Claude Haiku\nLLM"]
        T1["Tool: retrieve_similar_bugs"]
        T2["Tool: analyze_code"]
        T3["Tool: generate_fix"]
    end

    subgraph EvalLayer["Reliability Evaluator (evaluator.py)"]
        TC["6 Predefined Test Cases"]
        Guard["Guardrail: RAG-only fallback\n(no API key needed)"]
        Report["Pass/Fail Report\n+ Confidence Scores"]
    end

    subgraph Logic["Game Logic (logic_utils.py)"]
        Fns["get_range_for_difficulty\nparse_guess\ncheck_guess\nupdate_score"]
    end

    User -->|"paste code / play game"| AppLayer
    Tab2 -->|"1. query"| TFIDF
    TFIDF -->|"search"| KB
    KB -->|"top-k results"| TFIDF
    TFIDF -->|"2. retrieved patterns"| T1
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
    Tab1 --> Fns
    AppLayer -->|"structured report"| User
```
