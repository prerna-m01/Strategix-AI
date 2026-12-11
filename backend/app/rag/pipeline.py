from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.rag.business_data import build_business_document
from backend.app.rag.chunker import Chunk, chunk_document
from backend.app.rag.config import PRODUCTION_DOCUMENT_FILES
from backend.app.rag.embeddings import Embedder, TfidfEmbedder
from backend.app.rag.generator import Citation, ExtractiveAnswerGenerator
from backend.app.rag.loaders import load_documents
from backend.app.rag.retriever import SemanticIndex, retrieve
from backend.app.rag.semantic import get_semantic_embedder
from backend.app.rag.vector_store import InMemoryVectorStore


@dataclass
class KnowledgeBase:
    chunks: list[Chunk]
    embedder: Embedder
    store: InMemoryVectorStore
    # Meaning-based index over the same chunks; None means keyword-only.
    semantic: SemanticIndex | None = None


# Sentinel: "use the shared embedder if semantic search is available".
_DEFAULT = object()


def build_knowledge_base(
    document_paths: list[Path] | None = None,
    db: Session | None = None,
    semantic_embedder=_DEFAULT,
) -> KnowledgeBase:
    """Loads, chunks, embeds, and indexes the given documents (defaults
    to the real project documents in config.PRODUCTION_DOCUMENT_FILES).
    When a database session is given, the live business records
    (companies, departments, employees, clients, projects, campaigns,
    KPIs) are indexed too, as one generated document.

    Passages are indexed for keyword search (TF-IDF) and, when a semantic
    embedder is available, for meaning-based search too. Pass
    semantic_embedder=None to force keyword-only search.

    Safe to call with zero valid/non-empty documents -- returns a
    KnowledgeBase whose store reports is_empty(), rather than raising,
    so callers (in particular run_rag_query) can report that state
    honestly instead of crashing.
    """
    paths = (
        document_paths if document_paths is not None else PRODUCTION_DOCUMENT_FILES
    )
    documents = load_documents(paths)
    if db is not None:
        business_document = build_business_document(db)
        if business_document is not None:
            documents.append(business_document)
    chunks = [
        chunk for document in documents for chunk in chunk_document(document)
    ]

    embedder = TfidfEmbedder()
    store = InMemoryVectorStore()

    if chunks:
        texts = [chunk.index_text for chunk in chunks]
        embedder.fit(texts)
        vectors = embedder.embed(texts)
        store.index(chunks, vectors)

    if semantic_embedder is _DEFAULT:
        semantic_embedder = get_semantic_embedder()
    semantic = None
    if semantic_embedder is not None and chunks:
        semantic = SemanticIndex(
            embedder=semantic_embedder,
            vectors=semantic_embedder.passages([chunk.index_text for chunk in chunks]),
        )

    return KnowledgeBase(chunks=chunks, embedder=embedder, store=store, semantic=semantic)


@dataclass
class RAGResult:
    status: str  # "answered" | "no_context" | "empty_knowledge_base"
    query: str
    answer: str | None
    citations: list[Citation]
    retrieved_chunk_count: int
    message: str
    # "claude" when Claude wrote the answer, "extractive" for quoted lines.
    generator: str = "extractive"


ANSWER_SYSTEM_PROMPT = (
    "You answer questions about a company's business and about its insights "
    "dashboard, using only the numbered passages provided. Write for someone with "
    "no finance background: give the direct answer first, then brief supporting "
    "detail if it helps. Use numbers exactly as they appear; write money with $ and "
    "round large amounts (for example $47.1M). If the passages do not contain the "
    "answer, say so in one sentence and do not guess. Do not mention passages, "
    "sources or documents. No headings. At most 150 words."
)


def _write_answer(query: str, retrieval_result, llm_provider) -> str | None:
    """Claude's answer from the retrieved passages, or None on failure."""
    from backend.app.llm.claude import LLMError

    passages = "\n\n".join(
        f"[{number}] {scored.chunk.section or scored.chunk.title}\n{scored.chunk.text}"
        for number, scored in enumerate(retrieval_result.chunks, start=1)
    )
    try:
        return llm_provider.generate(
            ANSWER_SYSTEM_PROMPT, f"Passages:\n\n{passages}\n\nQuestion: {query}"
        )
    except LLMError:
        return None


def run_rag_query(
    query: str,
    knowledge_base: KnowledgeBase | None = None,
    llm_provider=None,
) -> RAGResult:
    """The real entrypoint: builds the production knowledge base by
    default (or accepts a prebuilt one, e.g. for tests against
    isolated fixtures), retrieves, and generates a grounded,
    citation-backed answer -- or reports honestly (empty_knowledge_base
    / no_context) instead of fabricating one. Mirrors the ML phase's
    run_campaign_revenue_baseline(db) entrypoint: real logic, no mocked
    shortcut, no invented output when the input doesn't support one.
    """
    kb = knowledge_base if knowledge_base is not None else build_knowledge_base()

    retrieval_result = retrieve(query, kb.embedder, kb.store, semantic=kb.semantic)
    grounded = ExtractiveAnswerGenerator(
        semantic_embedder=kb.semantic.embedder if kb.semantic else None
    ).generate(retrieval_result)

    answer, generator, message = grounded.answer, "extractive", grounded.message
    # Claude only writes an answer when relevant passages were found; an
    # unrelated question is still refused without calling it.
    if llm_provider is not None and grounded.status == "answered":
        written = _write_answer(query, retrieval_result, llm_provider)
        if written:
            answer, generator = written, "claude"
            message = f"Answer written by Claude from {len(retrieval_result.chunks)} passage(s)."

    return RAGResult(
        status=grounded.status,
        query=query,
        answer=answer,
        citations=grounded.citations,
        retrieved_chunk_count=len(retrieval_result.chunks),
        message=message,
        generator=generator,
    )
