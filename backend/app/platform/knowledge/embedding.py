from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any

from app.platform.knowledge.exceptions import EmbeddingError


class EmbeddingEngine(ABC):
    """Abstract base class for text embedding engines per TDD §4.1 and §39."""

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Generate vector embedding for a single text string."""
        ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate vector embeddings for a batch of text strings."""
        ...


class SentenceTransformerEngine(EmbeddingEngine):
    """Sentence Transformers implementation of EmbeddingEngine.

    Encapsulates sentence-transformers model loading and embedding inference.
    Default model: 'all-MiniLM-L6-v2' (384-dimensional dense vectors).
    """

    DEFAULT_MODEL_NAME = "all-MiniLM-L6-v2"

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or self.DEFAULT_MODEL_NAME
        self._model: Any | None = None

    def _get_model(self) -> Any:
        """Lazy load the SentenceTransformer model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
            except Exception as exc:
                raise EmbeddingError(
                    f"Failed to load SentenceTransformer model '{self.model_name}': {exc}"
                ) from exc
        return self._model

    async def embed(self, text: str) -> list[float]:
        """Embed a single text string using SentenceTransformer."""
        if not text or not text.strip():
            return []

        def _encode() -> list[float]:
            model = self._get_model()
            vec = model.encode(text, convert_to_numpy=True, show_progress_bar=False)
            return [float(x) for x in vec]

        try:
            return await asyncio.to_thread(_encode)
        except Exception as exc:
            if isinstance(exc, EmbeddingError):
                raise
            raise EmbeddingError(
                f"Failed to generate embedding for text: {exc}"
            ) from exc

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of text strings using SentenceTransformer."""
        if not texts:
            return []

        def _encode_batch() -> list[list[float]]:
            model = self._get_model()
            vecs = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return [[float(x) for x in row] for row in vecs]

        try:
            return await asyncio.to_thread(_encode_batch)
        except Exception as exc:
            if isinstance(exc, EmbeddingError):
                raise
            raise EmbeddingError(
                f"Failed to generate batch embeddings: {exc}"
            ) from exc
