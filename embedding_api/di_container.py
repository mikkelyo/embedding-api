"""Composition root for objects: the only module that may import every layer."""

from dependency_injector import containers, providers
from sentence_transformers import SentenceTransformer

from config import settings
from embedding_api.application.embedding_service import EmbeddingService
from embedding_api.application.health_service import HealthService
from embedding_api.infrastructure.embedding.e5_embedding_adapter import (
    E5EmbeddingAdapter,
)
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

    # The weights are ~2 GB; load them once per process, at startup.
    sentence_transformer = providers.Singleton(
        SentenceTransformer,
        model_name_or_path=settings.embedding_config.model_name,
        device=settings.embedding_config.device,
    )

    embedding_adapter = providers.Singleton(
        E5EmbeddingAdapter,
        model=sentence_transformer,
        model_name=settings.embedding_config.model_name,
        logger=logger,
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

    embedding_service = providers.Factory(
        EmbeddingService,
        logger=infrastructure.logger,
        embedding=infrastructure.embedding_adapter,
        metrics=infrastructure.metrics_adapter,
    )

    health_service = providers.Factory(
        HealthService, embedding=infrastructure.embedding_adapter
    )


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------
class Container(containers.DeclarativeContainer):
    """Root container composing infrastructure and services."""

    infrastructure = providers.Container(InfrastructureContainer)

    services = providers.Container(ServiceContainer, infrastructure=infrastructure)


container = Container()
