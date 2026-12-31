from __future__ import annotations

import torch

import encoder
import text


def test_encoder_shape_and_norm() -> None:
    vocab = text.build_vocab(["机械键盘", "键盘腕托", "九成新"])
    model = encoder.MeanPoolEncoder(len(vocab), dim=8)
    ids = torch.tensor(
        [text.encode(item, vocab, max_len=10) for item in ("机械键盘", "键盘腕托")],
        dtype=torch.long,
    )
    vectors = model(ids)
    assert vectors.shape == (2, 8)
    assert torch.allclose(vectors.norm(dim=1), torch.ones(2), atol=1e-5)


def test_padding_does_not_change_pooled_vector() -> None:
    vocab = text.build_vocab(["机械键盘"])
    model = encoder.MeanPoolEncoder(len(vocab), dim=8)
    short = torch.tensor([text.encode("机械键盘", vocab, max_len=4)], dtype=torch.long)
    long = torch.tensor([text.encode("机械键盘", vocab, max_len=8)], dtype=torch.long)
    assert torch.allclose(model(short), model(long), atol=1e-6)
