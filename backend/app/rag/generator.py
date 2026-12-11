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
    """Assembles an answer strictly from retrieved chunk text: it quotes
    the best-matching lines verbatim and cites where each came from, and
    never writes wording of its own. Used when no LLM is configured, and
    as the fallback when the LLM call fails.

    With a semantic embedder, lines are chosen by meaning, so a question
    that shares no words with the answer ("income" vs "revenue") still
    gets the right line instead of a passage's opening line.
    """

    # Lines this much less similar than the best line are dropped.
    SEMANTIC_MARGIN = 0.08
    SEMANTIC_LINE_FLOOR = 0.45
    MIN_LINE_WORDS = 3
    OVERLAP_BOOST = 0.04
    MAX_OVERLAP_BOOST = 0.2

    def __init__(self, semantic_embedder=None):
        self.semantic_embedder = semantic_embedder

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
            answer=self._best_lines(retrieval_result, self.semantic_embedder),
            citations=citations,
            message=f"Answer grounded in {len(citations)} source chunk(s).",
        )

    @classmethod
    def _best_lines(cls, retrieval_result: RetrievalResult, semantic_embedder=None) -> str:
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

        if semantic_embedder is not None:
            chosen = cls._semantic_lines(retrieval_result.query, candidates, semantic_embedder)
            if chosen:
                return "\n".join(f"[{source}] {line}" for *_, line, source in chosen)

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

    @classmethod
    def _semantic_lines(cls, query, candidates, semantic_embedder):
        """Lines closest in meaning to the question (ties: shared words,
        then passage rank). Empty when no line is close enough."""
        # Very short lines ("Revenue analytics") score high on meaning alone
        # while saying nothing; skip them.
        candidates = [c for c in candidates if len(c[3].split()) >= cls.MIN_LINE_WORDS]
        if not candidates:
            return []
        lines = [candidate[3] for candidate in candidates]
        query_terms = set(analyze(query))
        # Meaning first, plus a small boost for words actually shared with
        # the question, so "Data & Analytics revenue in 2025" prefers the
        # line naming that department and year.
        similarity = semantic_embedder.passages(lines) @ semantic_embedder.query(query) + [
            min(cls.OVERLAP_BOOST * _line_overlap(query_terms, line), cls.MAX_OVERLAP_BOOST)
            for line in lines
        ]
        best = float(similarity.max())
        floor = max(best - cls.SEMANTIC_MARGIN, cls.SEMANTIC_LINE_FLOOR)
        ranked = sorted(
            (
                (float(score), candidate)
                for score, candidate in zip(similarity, candidates, strict=True)
                if score >= floor
            ),
            key=lambda pair: (pair[0], pair[1][0], pair[1][1]),
            reverse=True,
        )
        return [candidate for _, candidate in ranked[:MAX_ANSWER_LINES]]
