from pathlib import Path

import numpy as np
import pytest

from backend.app.rag.chunker import Chunk, chunk_document
from backend.app.rag.config import PRODUCTION_DOCUMENT_FILES
from backend.app.rag.embeddings import NotFittedError, TfidfEmbedder
from backend.app.rag.generator import ExtractiveAnswerGenerator
from backend.app.rag.loaders import Document, load_documents
from backend.app.rag.pipeline import build_knowledge_base, run_rag_query
from backend.app.rag.retriever import retrieve
from backend.app.rag.vector_store import InMemoryVectorStore


# ---------------------------------------------------------------------------
# Test fixtures - clearly NOT production knowledge. Short, generic,
# non-business text used only to exercise chunking/embedding/retrieval
# mechanics. See backend/app/rag/README.md.
# ---------------------------------------------------------------------------


def _write(tmp_path: Path, name: str, content: str) -> Path:
    file_path = tmp_path / name
    file_path.write_text(content, encoding="utf-8")
    return file_path


FIXTURE_DOC_TREES = (
    "Maple trees are deciduous and are known for vivid autumn color. "
    "Maple syrup is harvested from the sap of sugar maple trees in "
    "early spring, usually before the leaves appear. "
) * 6

FIXTURE_DOC_OCTOPUS = (
    "Octopuses are marine invertebrates with eight arms and highly "
    "developed problem-solving abilities. Many octopus species can "
    "change both the color and texture of their skin for camouflage. "
) * 6


def _fixture_knowledge_base(tmp_path):
    trees_path = _write(tmp_path, "trees.md", FIXTURE_DOC_TREES)
    octopus_path = _write(tmp_path, "octopus.md", FIXTURE_DOC_OCTOPUS)
    return build_knowledge_base([trees_path, octopus_path])


# ---------------------------------------------------------------------------
# 1. Document loading
# ---------------------------------------------------------------------------


def test_load_documents_reads_existing_nonempty_files(tmp_path):
    path = _write(tmp_path, "trees.md", FIXTURE_DOC_TREES)

    documents = load_documents([path])

    assert len(documents) == 1
    assert documents[0].title == "trees.md"
    assert "Maple" in documents[0].text


def test_load_documents_skips_missing_and_empty_files(tmp_path):
    missing = tmp_path / "does_not_exist.md"
    empty = _write(tmp_path, "empty.md", "   ")
    real = _write(tmp_path, "real.md", "content")

    documents = load_documents([missing, empty, real])

    assert [document.title for document in documents] == ["real.md"]


def test_load_documents_assigns_unique_doc_ids(tmp_path):
    a = _write(tmp_path, "a.md", "content a")
    b = _write(tmp_path, "b.md", "content b")

    documents = load_documents([a, b])

    assert len({document.doc_id for document in documents}) == 2


# ---------------------------------------------------------------------------
# 2. Chunking + 3. metadata preservation
# ---------------------------------------------------------------------------


def test_chunk_document_splits_long_text_into_multiple_chunks_and_preserves_metadata():
    document = Document(
        doc_id="doc1", source_path="doc1.md", title="doc1.md", text=FIXTURE_DOC_TREES
    )

    chunks = chunk_document(document, chunk_size=20, chunk_overlap=5)

    assert len(chunks) > 1
    assert all(chunk.doc_id == "doc1" for chunk in chunks)
    assert all(chunk.source_path == "doc1.md" for chunk in chunks)
    assert all(chunk.title == "doc1.md" for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert all(chunk.chunk_id == f"doc1::{chunk.chunk_index}" for chunk in chunks)


def test_chunk_document_short_text_produces_single_chunk():
    document = Document(
        doc_id="doc2", source_path="doc2.md", title="doc2.md", text="short text only"
    )

    chunks = chunk_document(document, chunk_size=200, chunk_overlap=40)

    assert len(chunks) == 1
    assert chunks[0].text == "short text only"


def test_chunk_document_empty_text_produces_no_chunks():
    document = Document(doc_id="doc3", source_path="doc3.md", title="doc3.md", text="")

    assert chunk_document(document) == []


def test_chunk_document_rejects_overlap_not_smaller_than_size():
    document = Document(doc_id="doc4", source_path="doc4.md", title="doc4.md", text="a b c")

    with pytest.raises(ValueError):
        chunk_document(document, chunk_size=10, chunk_overlap=10)


# ---------------------------------------------------------------------------
# 4. Embedding / index creation
# ---------------------------------------------------------------------------


def test_tfidf_embedder_requires_fit_before_embed():
    embedder = TfidfEmbedder()

    with pytest.raises(NotFittedError):
        embedder.embed(["some text"])


def test_tfidf_embedder_embeds_after_fit():
    embedder = TfidfEmbedder()
    embedder.fit(["maple trees have leaves", "octopus arms suckers"])

    vectors = embedder.embed(["maple trees have leaves"])

    assert vectors.shape[0] == 1


def test_vector_store_search_respects_top_k_and_orders_by_score():
    store = InMemoryVectorStore()
    chunks = [
        Chunk(
            chunk_id=f"c::{i}",
            doc_id="c",
            source_path="c.md",
            title="c.md",
            chunk_index=i,
            text=f"chunk {i}",
        )
        for i in range(5)
    ]
    # Synthetic 2D vectors with a known cosine-similarity ordering against
    # the query [1, 0], so top-k slicing/ranking is verified independent
    # of TF-IDF vocabulary quirks: 0 (1.0) > 1 (~0.994) > 4 (~0.970) >
    # 3 (~0.707) > 2 (0.0).
    vectors = np.array(
        [
            [1.0, 0.0],
            [0.9, 0.1],
            [0.0, 1.0],
            [0.5, 0.5],
            [0.8, 0.2],
        ]
    )
    store.index(chunks, vectors)

    results = store.search(np.array([[1.0, 0.0]]), top_k=3)

    assert len(results) == 3
    assert [result.chunk.chunk_index for result in results] == [0, 1, 4]
    assert results[0].score >= results[1].score >= results[2].score


def test_vector_store_is_empty_until_indexed():
    store = InMemoryVectorStore()
    assert store.is_empty()

    document = Document(
        doc_id="d", source_path="d.md", title="d.md", text=FIXTURE_DOC_TREES
    )
    chunks = chunk_document(document, chunk_size=20, chunk_overlap=5)
    embedder = TfidfEmbedder()
    embedder.fit([chunk.text for chunk in chunks])
    vectors = embedder.embed([chunk.text for chunk in chunks])
    store.index(chunks, vectors)

    assert not store.is_empty()


# ---------------------------------------------------------------------------
# 5. Retrieval, 6. empty knowledge base, 7. no-context handling
# ---------------------------------------------------------------------------


def test_retrieve_returns_relevant_chunks_for_matching_query(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)

    result = retrieve("maple syrup sugar tree sap", kb.embedder, kb.store)

    assert result.status == "ok"
    assert result.chunks
    assert result.chunks[0].chunk.title == "trees.md"


def test_retrieve_reports_empty_knowledge_base_when_nothing_indexed(tmp_path):
    kb = build_knowledge_base([tmp_path / "does_not_exist.md"])

    result = retrieve("anything", kb.embedder, kb.store)

    assert result.status == "empty_knowledge_base"
    assert result.chunks == []


def test_retrieve_reports_no_context_for_unrelated_query(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)

    result = retrieve(
        "quarterly tax filing deadline extension form", kb.embedder, kb.store
    )

    assert result.status == "no_context"
    assert result.chunks == []


# ---------------------------------------------------------------------------
# 8. Grounded answer generation, 9. source attribution
# ---------------------------------------------------------------------------


def test_generate_answers_with_citations_when_context_found(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)
    retrieval = retrieve("maple syrup sugar tree sap", kb.embedder, kb.store)

    answer = ExtractiveAnswerGenerator().generate(retrieval)

    assert answer.status == "answered"
    assert answer.answer is not None
    assert "aple" in answer.answer  # tolerant of case (Maple/maple)
    assert answer.citations
    assert answer.citations[0].source_path.endswith("trees.md")
    assert answer.citations[0].score > 0


def test_generate_refuses_to_answer_without_context(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)
    retrieval = retrieve(
        "quarterly tax filing deadline extension form", kb.embedder, kb.store
    )

    answer = ExtractiveAnswerGenerator().generate(retrieval)

    assert answer.status == "no_context"
    assert answer.answer is None
    assert answer.citations == []


def test_generate_refuses_to_answer_from_empty_knowledge_base(tmp_path):
    kb = build_knowledge_base([tmp_path / "does_not_exist.md"])
    retrieval = retrieve("anything", kb.embedder, kb.store)

    answer = ExtractiveAnswerGenerator().generate(retrieval)

    assert answer.status == "empty_knowledge_base"
    assert answer.answer is None
    assert answer.citations == []


# ---------------------------------------------------------------------------
# 10. End-to-end RAG flow
# ---------------------------------------------------------------------------


def test_run_rag_query_end_to_end_with_fixture_knowledge_base(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)

    result = run_rag_query("maple syrup sugar tree sap", knowledge_base=kb)

    assert result.status == "answered"
    assert result.retrieved_chunk_count > 0
    assert result.citations
    assert result.answer is not None


def test_run_rag_query_end_to_end_no_context(tmp_path):
    kb = _fixture_knowledge_base(tmp_path)

    result = run_rag_query(
        "quarterly tax filing deadline extension form", knowledge_base=kb
    )

    assert result.status == "no_context"
    assert result.retrieved_chunk_count == 0
    assert result.answer is None
    assert result.citations == []


def test_run_rag_query_end_to_end_empty_knowledge_base(tmp_path):
    kb = build_knowledge_base([tmp_path / "does_not_exist.md"])

    result = run_rag_query("anything at all", knowledge_base=kb)

    assert result.status == "empty_knowledge_base"
    assert result.answer is None


def test_retrieve_does_not_fabricate_relevance_from_stopword_overlap():
    """Regression: a query with no real topical overlap with the corpus,
    but composed mostly of common English function words (what/is/how/
    does/have/...), must not score above MIN_SIMILARITY_SCORE just
    because those words also appear in the corpus. Otherwise the
    generator would "confidently" answer from irrelevant chunks -- the
    fabrication failure mode this project explicitly guards against."""
    existing_real_documents = [
        path
        for path in PRODUCTION_DOCUMENT_FILES
        if path.is_file() and path.read_text(encoding="utf-8").strip()
    ]
    assert existing_real_documents, "expected at least one real, non-empty project document"

    kb = build_knowledge_base()

    result = retrieve(
        "What is the capital of France and how many moons does Jupiter have?",
        kb.embedder,
        kb.store,
    )

    assert result.status == "no_context"
    assert result.chunks == []


def test_run_rag_query_against_real_production_documents():
    """The real entrypoint against the actual project documents -- no
    mocking, no fixtures. Mirrors
    test_run_campaign_revenue_baseline_reports_insufficient_data_on_real_db
    in the ML phase: verify the live pipeline behaves correctly against
    whatever real content currently exists, without assuming an outcome
    beyond what that content can support."""
    existing_real_documents = [
        path
        for path in PRODUCTION_DOCUMENT_FILES
        if path.is_file() and path.read_text(encoding="utf-8").strip()
    ]
    assert existing_real_documents, "expected at least one real, non-empty project document"

    result = run_rag_query("What is Strategix AI?")

    assert result.status == "answered"
    assert result.citations
    for citation in result.citations:
        assert citation.source_path
