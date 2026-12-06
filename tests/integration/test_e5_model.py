"""End-to-end check against the real multilingual-e5-large weights."""

import numpy as np
import pytest

from embedding_api.di_container import container
from embedding_api.domain.enums.input_type import InputType

pytestmark = pytest.mark.slow


async def test_matches_a_danish_query_to_the_right_english_passage() -> None:
    """Vectors are 1024-d, unit length, and multilingual retrieval works."""
    adapter = container.infrastructure.embedding_adapter()

    query = await adapter.embed(
        texts=["Hvad er hovedstaden i Danmark?"], input_type=InputType.QUERY
    )
    passages = await adapter.embed(
        texts=[
            "Copenhagen is the capital of Denmark.",
            "Bananas are rich in potassium.",
        ],
        input_type=InputType.PASSAGE,
    )

    q = np.array(query.embeddings[0])
    p = np.array(passages.embeddings)
    assert q.shape == (1024,)
    assert np.linalg.norm(q) == pytest.approx(1.0, abs=1e-3)
    similarity = p @ q
    assert similarity[0] > similarity[1]
