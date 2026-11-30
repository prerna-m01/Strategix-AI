import re
from itertools import pairwise
from typing import Protocol

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

_TOKEN = re.compile(r"[a-z0-9]{2,}")
_SUFFIXES = ("ations", "ation", "ions", "ion", "ings", "ing", "ed", "s")


def _stem(word: str) -> str:
    """Tiny suffix stripper so inflections match each other (route /
    routes / routing, predict / predicted / prediction, department /
    departments). Deliberately crude: it only has to be consistent
    between documents and queries, not linguistically correct."""
    if word.isdigit() or word.endswith("ss"):
        return word
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[: -len(suffix)]
            break
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    return word


def analyze(text: str) -> list[str]:
    """Lower-cases, drops English stop words, stems, and adds adjacent
    word pairs so phrases ("known limitations", "revenue model") count
    for more than their words scattered across a passage."""
    words = [
        _stem(token)
        for token in _TOKEN.findall(text.lower())
        if token not in ENGLISH_STOP_WORDS
    ]
    return words + [f"{a} {b}" for a, b in pairwise(words)]


class NotFittedError(Exception):
    """Raised when embed() is called before fit() has built a
    vocabulary -- mirrors the ML phase's refusal to silently produce a
    meaningless result (see ml/dataset.py::InsufficientDataError)
    rather than returning something that looks like an answer."""


class Embedder(Protocol):
    def fit(self, texts: list[str]) -> None: ...

    def embed(self, texts: list[str]): ...


class TfidfEmbedder:
    """Local, dependency-free (beyond scikit-learn, already a project
    dependency since the ML phase) embedding provider.

    No LLM/embedding-model API (OpenAI, Google Gemini, etc.) is
    configured anywhere in this project yet -- pyproject.toml has no
    such dependency, and config/settings.py has no API key handling
    for one. Rather than assume a provider that does not exist, this
    uses TF-IDF vectors: real, deterministic embeddings computed
    entirely locally from the actual document text.

    It conforms to the same `Embedder` interface a future real
    embedding-model provider would (fit/embed), so swapping providers
    later means adding one new class here -- not changing retriever.py,
    pipeline.py, or anything else that consumes an Embedder.
    """

    def __init__(self):
        # analyze() strips common words (the/is/how/does/...) from the
        # vocabulary. Without that, a query with no real topical
        # overlap with the corpus (e.g. a stopword-heavy question about
        # an unrelated subject) can still score above
        # config.MIN_SIMILARITY_SCORE purely from shared function words,
        # which would let the generator "confidently" answer from
        # irrelevant chunks -- the fabrication failure mode this project
        # explicitly guards against.
        # sublinear_tf keeps a word repeated many times in one passage
        # from drowning out the other query words.
        self._vectorizer = TfidfVectorizer(analyzer=analyze, sublinear_tf=True)
        self._fitted = False

    def fit(self, texts: list[str]) -> None:
        self._vectorizer.fit(texts)
        self._fitted = True

    def embed(self, texts: list[str]):
        if not self._fitted:
            raise NotFittedError(
                "TfidfEmbedder.embed() was called before fit(); the "
                "vectorizer's vocabulary comes from fit() and there is "
                "nothing to embed against yet."
            )
        return self._vectorizer.transform(texts)
