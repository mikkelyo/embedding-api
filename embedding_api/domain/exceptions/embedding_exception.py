"""Raised when the model fails to compute embeddings."""

from embedding_api.domain.enums.api_error_code import APIErrorCode
from embedding_api.domain.exceptions.api_exception import APIException


class EmbeddingException(APIException):
    """The model could not embed the request's texts."""

    def __init__(self, detail: str = "The model failed to compute embeddings.") -> None:
        super().__init__(error_code=APIErrorCode.EMBEDDING_ERROR, detail=detail)
