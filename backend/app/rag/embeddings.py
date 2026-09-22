from typing import Protocol

from sklearn.feature_extraction.text import TfidfVectorizer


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
        # stop_words="english" strips common words (the/is/how/does/...)
        # from the vocabulary. Without it, a query with no real topical
        # overlap with the corpus (e.g. a stopword-heavy question about
        # an unrelated subject) can still score above
        # config.MIN_SIMILARITY_SCORE purely from shared function words,
        # which would let the generator "confidently" answer from
        # irrelevant chunks -- the fabrication failure mode this project
        # explicitly guards against.
        self._vectorizer = TfidfVectorizer(stop_words="english")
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
