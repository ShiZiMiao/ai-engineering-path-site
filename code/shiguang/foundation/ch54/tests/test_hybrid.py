"""Tests for hybrid retrieval helpers."""

from __future__ import annotations

import numpy as np

from hybrid import rrf
from rerank import Standardizer, model_tokens


def test_rrf_prefers_documents_seen_by_both_lists() -> None:
    sparse = [0, 1, 2]
    dense = [2, 3, 4]
    fused = rrf([sparse, dense], k=0, top_k=5)
    assert fused[0] == 2


def test_rrf_dedupes() -> None:
    fused = rrf([[1, 2], [1, 3]], k=60, top_k=10)
    assert len(fused) == len(set(fused))


def test_standardizer_handles_zero_variance() -> None:
    features = np.array([[1.0, 2.0], [1.0, 4.0]])
    standardizer = Standardizer.fit(features)
    transformed = standardizer.transform(features)
    assert np.isfinite(transformed).all()
    assert model_tokens("K87 机械键盘") == {"k87"}
