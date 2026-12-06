"""Tests for the liveness and readiness probes."""

from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from dependency_injector import providers
from fastapi.testclient import TestClient

from api import app
from embedding_api.di_container import container
from embedding_api.domain.exceptions.embedding_exception import EmbeddingException


@pytest.fixture
def adapter() -> MagicMock:
    """Return a model stub that embeds successfully."""
    adapter = MagicMock()
    adapter.embed = AsyncMock()
    return adapter


@pytest.fixture
def client(adapter: MagicMock) -> Iterator[TestClient]:
    """Serve the app with the model replaced by a stub."""
    # Not used as a context manager, so the lifespan never loads the real model.
    container.infrastructure.embedding_adapter.override(providers.Object(adapter))
    try:
        yield TestClient(app)
    finally:
        container.infrastructure.embedding_adapter.reset_override()


class TestLive:
    """Cases for ``GET /health/live``."""

    def test_reports_ok_without_touching_the_model(
        self, client: TestClient, adapter: MagicMock
    ) -> None:
        """Liveness must stay cheap, so it never calls the model."""
        response = client.get("/health/live")

        assert response.status_code == 200
        assert response.text == "OK"
        adapter.embed.assert_not_awaited()


class TestReady:
    """Cases for ``GET /health/ready``."""

    def test_reports_ok_when_the_model_embeds(
        self, client: TestClient, adapter: MagicMock
    ) -> None:
        """Readiness proves the model works by embedding a tiny text."""
        response = client.get("/health/ready")

        assert response.status_code == 200
        adapter.embed.assert_awaited_once()

    def test_fails_when_the_model_fails(
        self, client: TestClient, adapter: MagicMock
    ) -> None:
        """A broken model takes the instance out of rotation."""
        adapter.embed.side_effect = EmbeddingException()

        response = client.get("/health/ready")

        assert response.status_code == 500
        assert response.json()["ErrorCode"] == "api/embedding-error"


class TestUnknownRoute:
    """Cases for routes that do not exist."""

    def test_keeps_its_404_inside_the_error_contract(self, client: TestClient) -> None:
        """A 404 keeps its status and the shared error body."""
        response = client.get("/does-not-exist")

        assert response.status_code == 404
        assert response.json()["ErrorCode"] == "api/error"
