"""Hybrid (meaning + keyword) search, tested with a small fake embedder
so no model is downloaded. The fake maps synonyms to the same concept,
which is what a real embedding model does for "income" and "revenue"."""

from pathlib import Path

import numpy as np

from backend.app.config.settings import settings
from backend.app.rag import semantic as semantic_module
from backend.app.rag.generator import ExtractiveAnswerGenerator
from backend.app.rag.pipeline import build_knowledge_base, run_rag_query
from backend.app.rag.retriever import retrieve

CONCEPTS = [
    {"revenue", "income", "earned", "earnings", "sales"},
    {"ceo", "runs", "leads", "boss", "chief"},
    {"client", "clients", "customer", "customers"},
    {"tree", "trees", "maple", "forest"},
]


class FakeEmbedder:
    """Bag-of-concepts vectors: texts sharing a concept point the same way."""

    def _vector(self, text: str) -> np.ndarray:
        words = {word.strip(".,?:;()").lower() for word in text.split()}
        vector = np.array([len(words & concept) for concept in CONCEPTS], dtype=float)
        vector = np.append(vector, 0.3)  # small shared component: unrelated texts are not orthogonal
        return vector / np.linalg.norm(vector)

    def passages(self, texts):
        return np.vstack([self._vector(text) for text in texts])

    def query(self, text):
        return self._vector(text)


DOC = """# Company facts

## Leadership

The chief executive is Elena Marsh, appointed in 2019.

## Results

Revenue for the analytics division was 47 million dollars in 2025.

## Forestry hobby club

Members plant a maple tree every spring.
"""


def _kb(tmp_path: Path, embedder=None):
    path = tmp_path / "facts.md"
    path.write_text(DOC, encoding="utf-8")
    return build_knowledge_base([path], semantic_embedder=embedder)


def test_meaning_finds_answers_that_share_no_words_with_the_question(tmp_path):
    kb = _kb(tmp_path, FakeEmbedder())

    result = run_rag_query("How much income did they make?", knowledge_base=kb)

    assert result.status == "answered"
    assert "Revenue for the analytics division" in result.answer.splitlines()[0]


def test_keyword_only_search_misses_the_synonym(tmp_path):
    kb = _kb(tmp_path, None)

    result = run_rag_query("How much income did they make?", knowledge_base=kb)

    assert result.status == "no_context"


def test_hybrid_search_still_refuses_unrelated_questions(tmp_path):
    kb = _kb(tmp_path, FakeEmbedder())

    result = retrieve(
        "What is the capital of France?", kb.embedder, kb.store, semantic=kb.semantic
    )

    assert result.status == "no_context"


def test_hybrid_results_carry_meaning_scores(tmp_path):
    kb = _kb(tmp_path, FakeEmbedder())

    result = retrieve("Who runs the company?", kb.embedder, kb.store, semantic=kb.semantic)

    assert result.status == "ok"
    assert result.chunks[0].semantic is not None
    assert "Leadership" in result.chunks[0].chunk.section


def test_generator_picks_the_line_by_meaning(tmp_path):
    kb = _kb(tmp_path, FakeEmbedder())
    retrieval = retrieve("Who is the boss?", kb.embedder, kb.store, semantic=kb.semantic)

    answer = ExtractiveAnswerGenerator(semantic_embedder=FakeEmbedder()).generate(retrieval)

    assert answer.status == "answered"
    assert "Elena Marsh" in answer.answer.splitlines()[0]


def test_shared_embedder_is_off_when_disabled(monkeypatch):
    monkeypatch.setattr(settings, "SEMANTIC_SEARCH_ENABLED", False)
    monkeypatch.setattr(semantic_module, "_instance", None)

    assert semantic_module.get_semantic_embedder() is None


def test_shared_embedder_falls_back_when_the_model_cannot_load(monkeypatch):
    monkeypatch.setattr(settings, "SEMANTIC_SEARCH_ENABLED", True)
    monkeypatch.setattr(semantic_module, "_instance", None)
    monkeypatch.setattr(semantic_module, "_unavailable", False)

    def broken(*args, **kwargs):
        raise OSError("no network")

    monkeypatch.setattr(semantic_module, "SemanticEmbedder", broken)

    assert semantic_module.get_semantic_embedder() is None
    # Remembered: later calls do not retry the download on every request.
    assert semantic_module._unavailable is True
