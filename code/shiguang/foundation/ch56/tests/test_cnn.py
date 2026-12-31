"""Smoke tests for the multi-head CNN."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from cnn import MultiHeadCNN  # noqa: E402


def test_forward_shapes() -> None:
    model = MultiHeadCNN()
    tensor = torch.randn(2, 3, 96, 96)
    category, color, condition = model(tensor)
    assert category.shape == (2, 4)
    assert color.shape == (2, 3)
    assert condition.shape == (2, 2)
