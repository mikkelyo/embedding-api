"""Composition root for objects: the only module that may import every layer."""

from dependency_injector import containers, providers

from config import settings
from embedding_api.infrastructure.logging.logger_factory import create_logger
from embedding_api.infrastructure.observability.logging_metrics_adapter import (
    LoggingMetricsAdapter,
)

PACKAGE_NAME = "embedding_api"


# ---------------------------------------------------------------------------
# Infrastructure
# ---------------------------------------------------------------------------
class InfrastructureContainer(containers.DeclarativeContainer):
    """Clients, adapters and loggers that talk to the world outside the process."""

    # Handlers are installed once per process, so the logger is shared.
    logger = providers.Singleton(
        create_logger, name=PACKAGE_NAME, level=settings.log_level
    )

    # One recorder per operation, so measurements never bleed between requests.
    metrics_adapter = providers.Factory(
        LoggingMetricsAdapter,
        logger=logger,
        namespace=settings.metrics_config.namespace,
        enabled=settings.metrics_config.enabled,
    )


# ---------------------------------------------------------------------------
# Services
# ---------------------------------------------------------------------------
class ServiceContainer(containers.DeclarativeContainer):
    """Use cases, wired to ports rather than to concrete adapters."""

    infrastructure: InfrastructureContainer = providers.DependenciesContainer()


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------
class Container(containers.DeclarativeContainer):
    """Root container composing infrastructure and services."""

    infrastructure = providers.Container(InfrastructureContainer)

    services = providers.Container(ServiceContainer, infrastructure=infrastructure)


container = Container()
