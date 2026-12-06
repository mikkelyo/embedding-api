"""Port exposing a text embedding model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from embedding_api.domain.embedding.embedding_result import EmbeddingResult
    from embedding_api.domain.enums.input_type import InputType


@runtime_checkable
class EmbeddingPort(Protocol):
    """Hides which model computes embeddings, how it is loaded and where it runs."""

    async def embed(
        self, *, texts: Sequence[str], input_type: InputType
    ) -> EmbeddingResult:
        """Return one normalised vector per text."""
        ...
