"""Routes exposing the embedding use case."""

from fastapi import APIRouter

from embedding_api.di_container import container
from embedding_api.presentation.api.security import AUTH
from embedding_api.presentation.api.v1.error_responses import ERROR_RESPONSES
from embedding_api.presentation.request_models.embed_request_model import (
    EmbedRequestModel,
)
from embedding_api.presentation.response_models.embed_response_model import (
    EmbedResponseModel,
)

router = APIRouter(tags=["embeddings"])


@router.post(
    "/embed",
    responses=ERROR_RESPONSES,
    dependencies=AUTH,
)
async def embed(request_model: EmbedRequestModel) -> EmbedResponseModel:
    """Embed texts with multilingual-e5-large."""
    embedding_service = container.services.embedding_service()
    result = await embedding_service.embed(
        texts=request_model.texts, input_type=request_model.input_type
    )
    return EmbedResponseModel(
        model=result.model,
        dimensions=len(result.embeddings[0]),
        embeddings=result.embeddings,
    )
