"""Resolves every provider in the real container to catch silent wiring drift."""

from embedding_api.application.ports.metrics_port import MetricsPort
from embedding_api.di_container import container
from embedding_api.infrastructure.observability.logging_metrics_adapter import (
    LoggingMetricsAdapter,
)


class TestInfrastructureContainer:
    """Every infrastructure provider resolves and satisfies its port."""

    def test_logger_is_shared_across_the_process(self) -> None:
        """A second logger would install a second set of handlers."""
        assert container.infrastructure.logger() is container.infrastructure.logger()

    def test_metrics_adapter_is_created_per_use(self) -> None:
        """A recorder is per-operation, so the provider must be a factory."""
        first = container.infrastructure.metrics_adapter()
        second = container.infrastructure.metrics_adapter()

        assert isinstance(first, LoggingMetricsAdapter)
        assert isinstance(first, MetricsPort)
        assert first is not second
