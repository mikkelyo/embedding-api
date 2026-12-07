"""Inbound DTO for the embed endpoint."""

from typing import Annotated

from pydantic import ConfigDict, Field, StringConstraints

from config import settings
from embedding_api.domain.enums.input_type import InputType
from embedding_api.presentation.request_models.base.base_request_model import (
    BaseRequestModel,
)

Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=settings.embedding_config.max_text_length,
    ),
]


class EmbedRequestModel(BaseRequestModel):
    """Texts to embed and whether they are queries or passages."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "Texts": ["Hvad er hovedstaden i Danmark?"],
                    "InputType": "query",
                }
            ]
        },
    )

    texts: list[Text] = Field(
        ...,
        alias="Texts",
        min_length=1,
        max_length=settings.embedding_config.max_batch_size,
        description=(
            "Texts to embed; blank texts are rejected. The model reads only the "
            "first 512 tokens of each text and silently ignores the rest."
        ),
    )
    input_type: InputType = Field(
        InputType.QUERY,
        alias="InputType",
        description="'query' for search queries, 'passage' for documents to search.",
    )
