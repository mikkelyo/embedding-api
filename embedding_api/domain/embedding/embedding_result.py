"""Vectors computed for a batch of texts."""

from pydantic import BaseModel


class EmbeddingResult(BaseModel):
    """One vector per input text, in input order, and the model that made them."""

    model: str
    embeddings: list[list[float]]
