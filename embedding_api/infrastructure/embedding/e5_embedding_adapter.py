"""Embedding adapter for E5 models, run through sentence-transformers."""

import asyncio
from collections.abc import Sequence
from logging import Logger

from sentence_transformers import SentenceTransformer

from embedding_api.domain.embedding.embedding_result import EmbeddingResult
from embedding_api.domain.enums.input_type import InputType
from embedding_api.domain.exceptions.embedding_exception import EmbeddingException


class E5EmbeddingAdapter:
    """Implements :class:`EmbeddingPort` for E5-family models."""

    def __init__(
        self, *, model: SentenceTransformer, model_name: str, logger: Logger
    ) -> None:
        self._model = model
        self._model_name = model_name
        self._logger = logger

    async def embed(
        self, *, texts: Sequence[str], input_type: InputType
    ) -> EmbeddingResult:
        """Return one normalised vector per text."""
        # E5 was trained with these prefixes; without them retrieval quality drops.
        prefixed = [f"{input_type.value}: {text}" for text in texts]
        try:
            # Inference is CPU-bound and would otherwise block the event loop.
            vectors = await asyncio.to_thread(
                self._model.encode,
                prefixed,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except Exception as error:
            self._logger.exception("Model %s failed to embed.", self._model_name)
            raise EmbeddingException() from error
        return EmbeddingResult(model=self._model_name, embeddings=vectors.tolist())
