"""Configuration for the embedding model and the limits on what it is sent."""

from pydantic import BaseModel, Field


class EmbeddingConfig(BaseModel):
    """Which model is served, where it runs, and how much one request may ask for."""

    model_name: str = Field(
        "intfloat/multilingual-e5-large", description="Hugging Face model id."
    )
    device: str = Field("cpu", description="Torch device, e.g. 'cpu' or 'cuda'.")
    max_batch_size: int = Field(
        64, ge=1, le=1024, description="Most texts accepted in one request."
    )
    # The model truncates at 512 tokens anyway; this only stops absurd payloads.
    max_text_length: int = Field(
        8192, ge=1, description="Most characters accepted in one text."
    )
