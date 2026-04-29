"""
RAG Retriever — loads the bug knowledge base and returns the most relevant
entries for a given query using TF-IDF cosine similarity.
"""

import json
import logging
import math
import re
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

KB_PATH = Path(__file__).parent / "knowledge_base" / "bugs.json"


def _load_kb() -> list[dict[str, Any]]:
    with open(KB_PATH, "r") as f:
        return json.load(f)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _build_tfidf(docs: list[str]) -> tuple[dict[str, float], list[dict[str, float]]]:
    N = len(docs)
    tokenized = [_tokenize(d) for d in docs]

    # document frequency
    df: dict[str, int] = {}
    for tokens in tokenized:
        for t in set(tokens):
            df[t] = df.get(t, 0) + 1

    idf = {t: math.log((N + 1) / (cnt + 1)) + 1 for t, cnt in df.items()}

    vectors: list[dict[str, float]] = []
    for tokens in tokenized:
        tf: dict[str, int] = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        vec = {t: (cnt / len(tokens)) * idf.get(t, 1) for t, cnt in tf.items()}
        vectors.append(vec)

    return idf, vectors


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    common = set(a) & set(b)
    dot = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class BugRetriever:
    def __init__(self) -> None:
        self._kb = _load_kb()
        docs = [
            f"{e['title']} {e['description']} {e['pattern']} {' '.join(e['tags'])}"
            for e in self._kb
        ]
        self._idf, self._vectors = _build_tfidf(docs)
        logger.info("BugRetriever loaded %d knowledge-base entries", len(self._kb))

    def retrieve(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return the top_k most relevant bug entries for the given query."""
        q_tokens = _tokenize(query)
        if not q_tokens:
            return []

        tf: dict[str, int] = {}
        for t in q_tokens:
            tf[t] = tf.get(t, 0) + 1
        q_vec = {t: (cnt / len(q_tokens)) * self._idf.get(t, 1) for t, cnt in tf.items()}

        scored = [
            (i, _cosine(q_vec, doc_vec))
            for i, doc_vec in enumerate(self._vectors)
        ]
        scored.sort(key=lambda x: x[1], reverse=True)

        results = []
        for idx, score in scored[:top_k]:
            if score > 0:
                entry = dict(self._kb[idx])
                entry["relevance_score"] = round(score, 4)
                results.append(entry)

        logger.info("RAG retrieved %d results for query: %r", len(results), query[:60])
        return results

    def retrieve_by_id(self, bug_id: str) -> dict[str, Any] | None:
        for entry in self._kb:
            if entry["id"] == bug_id:
                return entry
        return None


# Module-level singleton — reuse across calls
_retriever: BugRetriever | None = None


def get_retriever() -> BugRetriever:
    global _retriever
    if _retriever is None:
        _retriever = BugRetriever()
    return _retriever


def retrieve_bugs(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Convenience function — retrieve bugs matching a query."""
    return get_retriever().retrieve(query, top_k=top_k)
