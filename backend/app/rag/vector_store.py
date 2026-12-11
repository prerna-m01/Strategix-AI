from dataclasses import dataclass

from sklearn.metrics.pairwise import cosine_similarity

from backend.app.rag.chunker import Chunk


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float
    # Meaning-based similarity to the query, when semantic search ran.
    semantic: float | None = None


class InMemoryVectorStore:
    """Holds chunk vectors in memory only -- no database migration and
    no external vector database is introduced for this phase. The real
    document corpus (see config.PRODUCTION_DOCUMENT_FILES) is small
    enough that an in-memory index rebuilt per pipeline invocation (the
    same per-call recomputation pattern ml/pipeline.py already uses for
    the ML baseline) is sufficient. Nothing here claims to scale beyond
    that; a real vector database would be a drop-in replacement for
    this class if/when persistent RAG metadata is actually needed.
    """

    def __init__(self):
        self._chunks: list[Chunk] = []
        self._vectors = None

    def index(self, chunks: list[Chunk], vectors) -> None:
        self._chunks = chunks
        self._vectors = vectors

    def is_empty(self) -> bool:
        return len(self._chunks) == 0

    @property
    def chunks(self) -> list[Chunk]:
        return self._chunks

    def scores(self, query_vector):
        """Cosine similarity of the query to every indexed chunk, in index order."""
        if self.is_empty():
            return []
        return cosine_similarity(query_vector, self._vectors)[0]

    def search(self, query_vector, top_k: int) -> list[ScoredChunk]:
        if self.is_empty():
            return []

        scores = cosine_similarity(query_vector, self._vectors)[0]
        ranked = sorted(
            zip(self._chunks, scores), key=lambda pair: pair[1], reverse=True
        )
        return [
            ScoredChunk(chunk=chunk, score=float(score))
            for chunk, score in ranked[:top_k]
        ]
