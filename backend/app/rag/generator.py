from dataclasses import dataclass

from backend.app.rag.embeddings import analyze
from backend.app.rag.retriever import RetrievalResult

MAX_ANSWER_LINES = 4


@dataclass
class Citation:
    source_path: str
    title: str
    chunk_index: int
    score: float
    # The retrieved chunk text this citation points to, verbatim.
    excerpt: str = ""
    # Heading path of the section the excerpt came from ("" if none).
    section: str = ""


@dataclass
class GroundedAnswer:
    status: str  # "answered" | "no_context" | "empty_knowledge_base"
    answer: str | None
    citations: list[Citation]
    message: str


def _line_overlap(query_terms: set[str], line: str) -> int:
    terms = set(analyze(line))
    # A matched phrase (two-word term) counts double.
    return sum(2 if " " in term else 1 for term in query_terms & terms)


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

        citations = []
        for scored in retrieval_result.chunks:
            chunk = scored.chunk
            citations.append(
                Citation(
                    source_path=chunk.source_path,
                    title=chunk.title,
                    chunk_index=chunk.chunk_index,
                    score=scored.score,
                    excerpt=chunk.text,
                    section=chunk.section,
                )
            )

        return GroundedAnswer(
            status="answered",
            answer=self._best_lines(retrieval_result),
            citations=citations,
            message=f"Answer grounded in {len(citations)} source chunk(s).",
        )

    @staticmethod
    def _best_lines(retrieval_result: RetrievalResult) -> str:
        """Picks the retrieved lines that share the most terms with the
        question, quoted verbatim and prefixed with their source.
        Ties go to the higher-ranked passage. Falls back to the top
        passage's first line when the match came only from a section
        heading."""
        query_terms = set(analyze(retrieval_result.query))
        candidates = []
        seen = set()
        for rank, scored in enumerate(retrieval_result.chunks):
            chunk = scored.chunk
            # source_path, not title: several documents are "README.md".
            source = (
                f"{chunk.source_path} > {chunk.section}"
                if chunk.section
                else chunk.source_path
            )
            for position, line in enumerate(chunk.text.split("\n")):
                if line in seen:
                    continue
                seen.add(line)
                # The heading counts too: under "Loading data", a line
                # holding just a command still answers "how do I load
                # data?".
                overlap = _line_overlap(query_terms, f"{chunk.section}\n{line}")
                candidates.append((overlap, -rank, -position, line, source))

        best = max(candidate[0] for candidate in candidates)
        if best:
            chosen = sorted(
                (c for c in candidates if c[0] * 2 >= best),
                key=lambda c: c[:3],
                reverse=True,
            )[:MAX_ANSWER_LINES]
        else:
            # Only the section heading matched: quote the opening lines
            # of the best passage(s) in document order.
            chosen = sorted(candidates, key=lambda c: c[1:3], reverse=True)[
                :MAX_ANSWER_LINES
            ]
        return "\n".join(f"[{source}] {line}" for *_, line, source in chosen)
