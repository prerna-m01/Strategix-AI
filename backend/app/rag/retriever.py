from dataclasses import dataclass

import numpy as np

from backend.app.rag.config import (
    MIN_QUERY_COVERAGE,
    MIN_SIMILARITY_SCORE,
    SEMANTIC_MIN_SCORE,
    SEMANTIC_WEIGHT,
    TOP_K,
)
from backend.app.rag.embeddings import Embedder, analyze
from backend.app.rag.vector_store import InMemoryVectorStore, ScoredChunk


@dataclass
class RetrievalResult:
    status: str  # "ok" | "empty_knowledge_base" | "no_context"
    query: str
    chunks: list[ScoredChunk]
    message: str


@dataclass
class SemanticIndex:
    """Meaning-based vectors for every chunk in the store (same order),
    plus the embedder that turns a question into a comparable vector."""

    embedder: object  # SemanticEmbedder (kept loose so tests can pass a fake)
    vectors: np.ndarray


def _query_coverage(query: str, chunks: list[ScoredChunk]) -> float:
    query_words = {term for term in analyze(query) if " " not in term}
    if not query_words:
        return 1.0
    found = set()
    for scored in chunks:
        found.update(analyze(scored.chunk.index_text))
    return len(query_words & found) / len(query_words)


def _no_context(query: str) -> RetrievalResult:
    return RetrievalResult(
        status="no_context",
        query=query,
        chunks=[],
        message="No indexed content is relevant to this query.",
    )


def _ok(query: str, chunks: list[ScoredChunk]) -> RetrievalResult:
    return RetrievalResult(
        status="ok",
        query=query,
        chunks=chunks,
        message=f"Retrieved {len(chunks)} relevant chunk(s).",
    )


def retrieve(
    query: str,
    embedder: Embedder,
    store: InMemoryVectorStore,
    top_k: int = TOP_K,
    min_score: float = MIN_SIMILARITY_SCORE,
    min_coverage: float = MIN_QUERY_COVERAGE,
    semantic: SemanticIndex | None = None,
) -> RetrievalResult:
    """Keyword (TF-IDF) retrieval, or hybrid keyword + meaning retrieval
    when a SemanticIndex is given.

    Never force-matches an unrelated question to the nearest passage:
    a passage counts only if its meaning is close (SEMANTIC_MIN_SCORE)
    or it shares enough real words with the question (min_score plus the
    query-coverage check). An empty store is reported distinctly from a
    question nothing answers.
    """
    if store.is_empty():
        return RetrievalResult(
            status="empty_knowledge_base",
            query=query,
            chunks=[],
            message="The knowledge base has no indexed documents.",
        )

    query_vector = embedder.embed([query])

    if semantic is None:
        candidates = store.search(query_vector, top_k=top_k)
        relevant = [candidate for candidate in candidates if candidate.score >= min_score]
        if relevant and _query_coverage(query, relevant) < min_coverage:
            relevant = []
        return _ok(query, relevant) if relevant else _no_context(query)

    lexical = np.asarray(store.scores(query_vector), dtype=float)
    meaning = semantic.vectors @ semantic.embedder.query(query)
    hybrid = SEMANTIC_WEIGHT * meaning + (1 - SEMANTIC_WEIGHT) * lexical
    order = np.argsort(-hybrid)[:top_k]
    top = [
        ScoredChunk(chunk=store.chunks[i], score=float(hybrid[i]), semantic=float(meaning[i]))
        for i in order
    ]

    # Strong meaning matches answer the question even without shared words.
    if any(scored.semantic >= SEMANTIC_MIN_SCORE for scored in top):
        relevant = [
            scored
            for scored, i in zip(top, order, strict=True)
            if scored.semantic >= SEMANTIC_MIN_SCORE or lexical[i] >= min_score
        ]
        return _ok(query, relevant)

    # Otherwise fall back to the keyword rules.
    relevant = [scored for scored, i in zip(top, order, strict=True) if lexical[i] >= min_score]
    if relevant and _query_coverage(query, relevant) < min_coverage:
        relevant = []
    return _ok(query, relevant) if relevant else _no_context(query)
