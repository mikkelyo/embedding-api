"""Use case: tell a probe whether this instance can serve embeddings."""

from __future__ import annotations

from embedding_api.application.ports.embedding_port import EmbeddingPort
from embedding_api.domain.enums.input_type import InputType


class HealthService:
    """Checks readiness by doing the real work on a tiny input."""

    def __init__(self, *, embedding: EmbeddingPort) -> None:
        self._embedding = embedding

    async def check_ready(self) -> None:
        """Raise unless the model can embed a text right now."""
        # A loaded model is not enough: this catches a model that loads but fails.
        await self._embedding.embed(texts=["ping"], input_type=InputType.QUERY)
