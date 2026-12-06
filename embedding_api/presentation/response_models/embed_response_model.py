"""Outbound DTO for the embed endpoint."""

from pydantic import Field

from embedding_api.presentation.response_models.base.base_response_model import (
    BaseResponseModel,
)


class EmbedResponseModel(BaseResponseModel):
    """One normalised vector per input text, in input order."""

    model: str = Field(..., alias="Model", description="Model that made the vectors.")
    dimensions: int = Field(..., alias="Dimensions", description="Length of a vector.")
    embeddings: list[list[float]] = Field(
        ..., alias="Embeddings", description="One vector per text, in input order."
    )
