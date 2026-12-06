"""Resolves every provider in the real container to catch silent wiring drift."""

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from dependency_injector import providers

from embedding_api.application.embedding_service import EmbeddingService
from embedding_api.application.health_service import HealthService
from embedding_api.application.ports.embedding_port import EmbeddingPort
from embedding_api.application.ports.metrics_port import MetricsPort
from embedding_api.di_container import container
from embedding_api.infrastructure.embedding.e5_embedding_adapter import (
    E5EmbeddingAdapter,
)
from embedding_api.infrastructure.observability.logging_metrics_adapter import (
    LoggingMetricsAdapter,
)


@pytest.fixture(autouse=True)
def fake_model() -> Iterator[None]:
    """Stand in for the real weights, which take a minute and ~2 GB to load."""
    container.infrastructure.sentence_transformer.override(
        providers.Object(MagicMock())
    )
    container.reset_singletons()
    yield
    container.infrastructure.sentence_transformer.reset_override()
    container.reset_singletons()


class TestInfrastructureContainer:
    """Every infrastructure provider resolves and satisfies its port."""

    def test_logger_is_shared_across_the_process(self) -> None:
        """A second logger would install a second set of handlers."""
        assert container.infrastructure.logger() is container.infrastructure.logger()

    def test_embedding_adapter_is_shared_and_satisfies_its_port(self) -> None:
        """The model is loaded once per process, so the adapter is a singleton."""
        adapter = container.infrastructure.embedding_adapter()

        assert isinstance(adapter, E5EmbeddingAdapter)
        assert isinstance(adapter, EmbeddingPort)
        assert adapter is container.infrastructure.embedding_adapter()

    def test_metrics_adapter_is_created_per_use(self) -> None:
        """A recorder is per-operation, so the provider must be a factory."""
        first = container.infrastructure.metrics_adapter()
        second = container.infrastructure.metrics_adapter()

        assert isinstance(first, LoggingMetricsAdapter)
        assert isinstance(first, MetricsPort)
        assert first is not second


class TestServiceContainer:
    """Every use case resolves with its collaborators wired to ports."""

    def test_embedding_service_is_created_per_request(self) -> None:
        """A use case holds a per-request metrics recorder, so it is a factory."""
        first = container.services.embedding_service()

        assert isinstance(first, EmbeddingService)
        assert first is not container.services.embedding_service()

    def test_health_service_resolves(self) -> None:
        """The readiness probe reaches the same model the endpoint uses."""
        assert isinstance(container.services.health_service(), HealthService)
