"""Tests for the embedding adapters."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from embed import hash_embed, load_ch17_encoder

CH17 = Path(__file__).resolve().parents[2] / "ch53"


def test_hash_embed_is_deterministic_and_normalized() -> None:
    first = hash_embed("K87 机械键盘 黑色")
    second = hash_embed("K87 机械键盘 黑色")
    assert np.allclose(first, second)
    assert np.isclose(np.linalg.norm(first), 1.0)


@pytest.mark.skipif(
    not (CH17 / "results" / "model.pt").exists(), reason="chapter 17 checkpoint missing"
)
def test_load_ch17_encoder_dimension() -> None:
    model, vocab, config = load_ch17_encoder(CH17)
    assert config["embed_dim"] == 64
    assert len(vocab) > 2
    assert model.embedding.embedding_dim == 64
