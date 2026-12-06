"""Tests for the embedding use case."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from embedding_api.application.embedding_service import EmbeddingService
from embedding_api.domain.embedding.embedding_result import EmbeddingResult
from embedding_api.domain.enums.input_type import InputType

RESULT = EmbeddingResult(model="test-model", embeddings=[[0.6, 0.8], [1.0, 0.0]])


@pytest.fixture
def embedding() -> MagicMock:
    """Return a model that answers with fixed vectors."""
    port = MagicMock()
    port.embed = AsyncMock(return_value=RESULT)
    return port


@pytest.fixture
def metrics() -> MagicMock:
    """Return a metrics recorder that records nothing."""
    return MagicMock()


@pytest.fixture
def service(embedding: MagicMock, metrics: MagicMock) -> EmbeddingService:
    """Return the use case under test."""
    return EmbeddingService(logger=MagicMock(), embedding=embedding, metrics=metrics)


class TestEmbed:
    """Cases for :meth:`EmbeddingService.embed`."""

    async def test_returns_the_models_vectors(
        self, service: EmbeddingService, embedding: MagicMock
    ) -> None:
        """Texts and input type reach the model unchanged."""
        result = await service.embed(texts=["a", "b"], input_type=InputType.PASSAGE)

        assert result == RESULT
        embedding.embed.assert_awaited_once_with(
            texts=["a", "b"], input_type=InputType.PASSAGE
        )

    async def test_records_volume_and_latency(
        self, service: EmbeddingService, metrics: MagicMock
    ) -> None:
        """Request count, text count and duration feed the alerting."""
        await service.embed(texts=["a", "b"], input_type=InputType.QUERY)

        metrics.increment.assert_any_call(name="embedding.requested")
        metrics.increment.assert_any_call(name="embedding.texts", value=2)
        metrics.record_duration.assert_called_once()
