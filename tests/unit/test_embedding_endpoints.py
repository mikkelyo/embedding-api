"""Tests for the HTTP contract of the embed endpoint."""

from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from dependency_injector import providers
from fastapi.testclient import TestClient

from app import app
from config import settings
from embedding_api.di_container import container
from embedding_api.domain.embedding.embedding_result import EmbeddingResult
from embedding_api.domain.enums.input_type import InputType
from embedding_api.domain.exceptions.embedding_exception import EmbeddingException

AUTH_HEADERS = {"Authorization": "Bearer test-service-api-key"}


@pytest.fixture
def adapter() -> MagicMock:
    """Return a model stub answering with one 2-d vector per text."""
    adapter = MagicMock()
    adapter.embed = AsyncMock(
        side_effect=lambda texts, input_type: EmbeddingResult(
            model="test-model", embeddings=[[0.6, 0.8] for _ in texts]
        )
    )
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


def post(client: TestClient, body: object) -> dict:
    """POST ``body`` to the embed endpoint and return the parsed response."""
    response = client.post("/v1/embed", json=body, headers=AUTH_HEADERS)
    return {"status": response.status_code, **response.json()}


class TestEmbed:
    """Cases for ``POST /v1/embed``."""

    def test_answers_in_pascal_case(self, client: TestClient) -> None:
        """The wire contract is PascalCase while Python stays snake_case."""
        response = post(client, {"Texts": ["hej", "hello"], "InputType": "passage"})

        assert response == {
            "status": 200,
            "Model": "test-model",
            "Dimensions": 2,
            "Embeddings": [[0.6, 0.8], [0.6, 0.8]],
        }

    def test_defaults_to_query_and_strips_whitespace(
        self, client: TestClient, adapter: MagicMock
    ) -> None:
        """Most callers embed a search query, so that is the default."""
        post(client, {"Texts": ["  hej  "]})

        adapter.embed.assert_awaited_once_with(
            texts=["hej"], input_type=InputType.QUERY
        )

    def test_rejects_a_missing_token(self, client: TestClient) -> None:
        """The endpoint is not public."""
        response = client.post("/v1/embed", json={"Texts": ["hej"]})

        assert response.status_code == 401

    @pytest.mark.parametrize(
        "body",
        [
            {},
            {"Texts": []},
            {"Texts": ["   "]},
            {"Texts": ["hej"], "InputType": "document"},
            {"Texts": ["x" * (settings.embedding_config.max_text_length + 1)]},
            {"Texts": ["hej"] * (settings.embedding_config.max_batch_size + 1)},
        ],
        ids=[
            "missing",
            "empty",
            "blank",
            "bad-type",
            "too-long",
            "too-many",
        ],
    )
    def test_rejects_an_invalid_body(self, client: TestClient, body: object) -> None:
        """Every validation failure is a 400 naming the offending field."""
        response = post(client, body)

        assert response["status"] == 400
        assert response["ErrorCode"] == "api/validation-error"
        assert response["Errors"]

    def test_reports_a_model_failure(
        self, client: TestClient, adapter: MagicMock
    ) -> None:
        """A failing model is a server error with its own error code."""
        adapter.embed.side_effect = EmbeddingException()

        response = post(client, {"Texts": ["hej"]})

        assert response["status"] == 500
        assert response["ErrorCode"] == "api/embedding-error"
