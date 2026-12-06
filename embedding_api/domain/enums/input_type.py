"""Whether a text is a search query or a passage to be searched."""

from enum import Enum


class InputType(str, Enum):
    """Retrieval role of a text; asymmetric models embed the two differently."""

    QUERY: str = "query"
    PASSAGE: str = "passage"
