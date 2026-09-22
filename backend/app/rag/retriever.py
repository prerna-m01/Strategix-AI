from dataclasses import dataclass

from backend.app.rag.config import MIN_SIMILARITY_SCORE, TOP_K
from backend.app.rag.embeddings import Embedder
from backend.app.rag.vector_store import InMemoryVectorStore, ScoredChunk


@dataclass
class RetrievalResult:
    status: str  # "ok" | "empty_knowledge_base" | "no_context"
    query: str
    chunks: list[ScoredChunk]
    message: str


def retrieve(
    query: str,
    embedder: Embedder,
    store: InMemoryVectorStore,
    top_k: int = TOP_K,
    min_score: float = MIN_SIMILARITY_SCORE,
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
