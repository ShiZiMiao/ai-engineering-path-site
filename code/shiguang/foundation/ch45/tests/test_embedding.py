from __future__ import annotations

import torch

from embedding import cosine_similarity, make_embedding


def test_embedding_shape_and_parameter_count() -> None:
    embedding = make_embedding()
    assert tuple(embedding.weight.shape) == (12, 8)
    assert sum(parameter.numel() for parameter in embedding.parameters()) == 96


def test_padding_row_is_zero() -> None:
    embedding = make_embedding()
    assert float(embedding.weight[0].norm()) == 0.0


def test_cosine_self_is_one() -> None:
    embedding = make_embedding()
    vector = embedding.weight[2]
    assert abs(cosine_similarity(vector, vector) - 1.0) < 1e-6


def test_lookup_shape() -> None:
    embedding = make_embedding()
    ids = torch.tensor([[2, 3, 4], [5, 6, 7]], dtype=torch.long)
    assert tuple(embedding(ids).shape) == (2, 3, 8)
