"""Semantic (meaning-based) embeddings for the knowledge base.

Uses a small open embedding model (BAAI/bge-small-en-v1.5 by default,
about 70 MB) through `fastembed`, which runs on ONNX without PyTorch and
needs no API key. The model is downloaded once and cached.

Vectors are cached per text, so a knowledge base rebuilt on every
request only embeds passages it has not seen before. If the model
cannot be loaded (no network on first use, disabled in settings), the
caller gets None and search falls back to keyword (TF-IDF) matching.
"""

import threading

import numpy as np

from backend.app.config.settings import settings
from backend.app.core.logger import logger


class SemanticEmbedder:
    def __init__(self, model_name: str, cache_dir: str | None = None):
        from fastembed import TextEmbedding

        self.model_name = model_name
        self._model = TextEmbedding(model_name, cache_dir=cache_dir)
        self._passages: dict[str, np.ndarray] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _normalise(vectors) -> np.ndarray:
        matrix = np.asarray(list(vectors), dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.where(norms == 0, 1, norms)

    def passages(self, texts: list[str]) -> np.ndarray:
        """Unit-length vectors for passages, one row per text."""
        with self._lock:
            missing = [text for text in dict.fromkeys(texts) if text not in self._passages]
            if missing:
                for text, vector in zip(
                    missing, self._normalise(self._model.passage_embed(missing)), strict=True
                ):
                    self._passages[text] = vector
            if not texts:
                return np.zeros((0, 0), dtype=np.float32)
            return np.vstack([self._passages[text] for text in texts])

    def query(self, text: str) -> np.ndarray:
        """Unit-length vector for a search query."""
        return self._normalise(self._model.query_embed([text]))[0]


_instance: SemanticEmbedder | None = None
_unavailable = False
_load_lock = threading.Lock()


def get_semantic_embedder() -> SemanticEmbedder | None:
    """The shared embedder, or None when semantic search is switched off
    or the model could not be loaded (logged once)."""
    global _instance, _unavailable
    if not settings.SEMANTIC_SEARCH_ENABLED or _unavailable:
        return None
    if _instance is not None:
        return _instance
    with _load_lock:
        if _instance is None and not _unavailable:
            try:
                _instance = SemanticEmbedder(
                    settings.EMBEDDING_MODEL, cache_dir=settings.EMBEDDING_CACHE_DIR
                )
            except Exception as error:  # missing package, no network, bad cache  # noqa: BLE001
                _unavailable = True
                logger.warning(
                    "Semantic search unavailable, using keyword search only: %s", error
                )
    return _instance
