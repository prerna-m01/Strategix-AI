from dataclasses import dataclass

from backend.app.rag.config import MIN_QUERY_COVERAGE, MIN_SIMILARITY_SCORE, TOP_K
from backend.app.rag.embeddings import Embedder, analyze
from backend.app.rag.vector_store import InMemoryVectorStore, ScoredChunk


@dataclass
class RetrievalResult:
    status: str  # "ok" | "empty_knowledge_base" | "no_context"
    query: str
    chunks: list[ScoredChunk]
    message: str


def _query_coverage(query: str, chunks: list[ScoredChunk]) -> float:
    query_words = {term for term in analyze(query) if " " not in term}
    if not query_words:
        return 1.0
    found = set()
    for scored in chunks:
        found.update(analyze(scored.chunk.index_text))
    return len(query_words & found) / len(query_words)


def retrieve(
    query: str,
    embedder: Embedder,
    store: InMemoryVectorStore,
    top_k: int = TOP_K,
    min_score: float = MIN_SIMILARITY_SCORE,
    min_coverage: float = MIN_QUERY_COVERAGE,
) -> RetrievalResult:
    """Never returns chunks the query has no real lexical overlap with:
    below `min_score`, the query is treated as out-of-context rather
    than force-matched to the nearest (still irrelevant) chunk. An
    empty store is reported distinctly from an in-context-but-no-match
    query, since the caller (and the generator downstream) needs to
    tell "nothing is indexed" apart from "something is indexed but
    doesn't answer this"."""
    if store.is_empty():
        return RetrievalResult(
            status="empty_knowledge_base",
            query=query,
            chunks=[],
            message="The knowledge base has no indexed documents.",
        )

    query_vector = embedder.embed([query])
    candidates = store.search(query_vector, top_k=top_k)
    relevant = [candidate for candidate in candidates if candidate.score >= min_score]

    if relevant and _query_coverage(query, relevant) < min_coverage:
        relevant = []

    if not relevant:
        return RetrievalResult(
            status="no_context",
            query=query,
            chunks=[],
            message="No indexed content is relevant to this query.",
        )

    return RetrievalResult(
        status="ok",
        query=query,
        chunks=relevant,
        message=f"Retrieved {len(relevant)} relevant chunk(s).",
    )
