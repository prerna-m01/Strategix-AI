from dataclasses import dataclass

from backend.app.rag.retriever import RetrievalResult


@dataclass
class Citation:
    source_path: str
    title: str
    chunk_index: int
    score: float


@dataclass
class GroundedAnswer:
    status: str  # "answered" | "no_context" | "empty_knowledge_base"
    answer: str | None
    citations: list[Citation]
    message: str


class ExtractiveAnswerGenerator:
    """Assembles an answer strictly from retrieved chunk text -- there
    is no LLM call here. No LLM provider (Google Gemini or otherwise,
    per the README's "Planned AI Stack") is configured anywhere in this
    project yet, so this generator never invents wording beyond what
    is already in the indexed source documents: it quotes the
    retrieved chunks verbatim and cites where each one came from.

    It conforms to the same interface a future real LLM-based
    generator would need (`generate(retrieval_result) -> GroundedAnswer`),
    so swapping in one later doesn't require changing pipeline.py.
    """

    def generate(self, retrieval_result: RetrievalResult) -> GroundedAnswer:
        if retrieval_result.status == "empty_knowledge_base":
            return GroundedAnswer(
                status="empty_knowledge_base",
                answer=None,
                citations=[],
                message="No documents are indexed; nothing to answer from.",
            )

        if retrieval_result.status == "no_context":
            return GroundedAnswer(
                status="no_context",
                answer=None,
                citations=[],
                message=(
                    "No relevant context was found for this query; "
                    "refusing to generate an unsupported answer."
                ),
            )

        excerpts = []
        citations = []
        for scored in retrieval_result.chunks:
            chunk = scored.chunk
            excerpts.append(f"[{chunk.title}] {chunk.text}")
            citations.append(
                Citation(
                    source_path=chunk.source_path,
                    title=chunk.title,
                    chunk_index=chunk.chunk_index,
                    score=scored.score,
                )
            )

        return GroundedAnswer(
            status="answered",
            answer="\n\n".join(excerpts),
            citations=citations,
            message=f"Answer grounded in {len(citations)} source chunk(s).",
        )
