"""Use case: turn a caller's texts into embedding vectors."""

from __future__ import annotations

import time
from collections.abc import Sequence
from logging import Logger

from embedding_api.application.ports.embedding_port import EmbeddingPort
from embedding_api.application.ports.metrics_port import MetricsPort
from embedding_api.domain.embedding.embedding_result import EmbeddingResult
from embedding_api.domain.enums.input_type import InputType


class EmbeddingService:
    """Embeds texts with the configured model and records how it went."""

    def __init__(
        self, *, logger: Logger, embedding: EmbeddingPort, metrics: MetricsPort
    ) -> None:
        self._logger = logger
        self._embedding = embedding
        self._metrics = metrics

    async def embed(
        self, *, texts: Sequence[str], input_type: InputType
    ) -> EmbeddingResult:
        """Embed ``texts`` as queries or passages."""
        self._metrics.increment(name="embedding.requested")
        self._metrics.increment(name="embedding.texts", value=len(texts))
        started = time.perf_counter()

        result = await self._embedding.embed(texts=texts, input_type=input_type)

        self._metrics.record_duration(
            name="embedding.duration", seconds=time.perf_counter() - started
        )
        self._logger.info("Embedded %d %s texts.", len(texts), input_type.value)
        return result
