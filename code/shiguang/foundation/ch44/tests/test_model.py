from __future__ import annotations

import torch

from model import TransformerClassifier, count_parameters


def test_forward_shape_and_parameters() -> None:
    torch.manual_seed(0)
    model = TransformerClassifier(vocab_size=109, num_classes=3)
    ids = torch.randint(2, 109, (4, 10))
    lengths = torch.tensor([10, 8, 6, 4])

    logits = model(ids, lengths)
    assert tuple(logits.shape) == (4, 3)
    assert count_parameters(model) == 106755


def test_forward_without_position_and_with_causal() -> None:
    torch.manual_seed(0)
    model = TransformerClassifier(vocab_size=109, num_classes=3)
    ids = torch.randint(2, 109, (2, 7))
    lengths = torch.tensor([7, 5])

    no_pos = model(ids, lengths, use_pos=False)
    causal = model(ids, lengths, causal=True)
    assert tuple(no_pos.shape) == (2, 3)
    assert tuple(causal.shape) == (2, 3)
    assert torch.isfinite(no_pos).all()
    assert torch.isfinite(causal).all()
