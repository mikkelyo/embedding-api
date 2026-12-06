"""Tests for the E5 embedding adapter."""

from unittest.mock import MagicMock

import numpy as np
import pytest

from embedding_api.application.ports.embedding_port import EmbeddingPort
from embedding_api.domain.enums.input_type import InputType
from embedding_api.domain.exceptions.embedding_exception import EmbeddingException
from embedding_api.infrastructure.embedding.e5_embedding_adapter import (
    E5EmbeddingAdapter,
)


@pytest.fixture
def model() -> MagicMock:
    """Return a sentence-transformers model that answers with fixed vectors."""
    model = MagicMock()
    model.encode.return_value = np.array([[0.6, 0.8]], dtype=np.float32)
    return model


@pytest.fixture
def adapter(model: MagicMock) -> E5EmbeddingAdapter:
    """Return the adapter under test."""
    return E5EmbeddingAdapter(model=model, model_name="test-model", logger=MagicMock())


class TestEmbed:
    """Cases for :meth:`E5EmbeddingAdapter.embed`."""

    def test_satisfies_the_embedding_port(self, adapter: E5EmbeddingAdapter) -> None:
        """Adapters conform structurally, so conformance is asserted here."""
        assert isinstance(adapter, EmbeddingPort)

    @pytest.mark.parametrize("input_type", list(InputType))
    async def test_prefixes_texts_with_their_input_type(
        self, adapter: E5EmbeddingAdapter, model: MagicMock, input_type: InputType
    ) -> None:
        """E5 expects 'query: ' or 'passage: ' in front of every text."""
        await adapter.embed(texts=["hej"], input_type=input_type)

        model.encode.assert_called_once_with(
            [f"{input_type.value}: hej"],
            normalize_embeddings=True,
            show_progress_bar=False,
        )

    async def test_returns_vectors_as_plain_floats(
        self, adapter: E5EmbeddingAdapter
    ) -> None:
        """No numpy type leaks past the boundary."""
        result = await adapter.embed(texts=["hej"], input_type=InputType.QUERY)

        assert result.model == "test-model"
        assert result.embeddings[0] == pytest.approx([0.6, 0.8])
        assert type(result.embeddings[0][0]) is float

    async def test_translates_a_model_failure(
        self, adapter: E5EmbeddingAdapter, model: MagicMock
    ) -> None:
        """Vendor exceptions become domain exceptions at the boundary."""
        model.encode.side_effect = RuntimeError("out of memory")

        with pytest.raises(EmbeddingException):
            await adapter.embed(texts=["hej"], input_type=InputType.QUERY)
