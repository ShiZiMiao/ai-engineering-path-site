from __future__ import annotations

import torch

from attention import (
    causal_mask,
    combine_masks,
    scaled_dot_product_attention,
    sinusoidal_positional_encoding,
)


def _fixed_tensors() -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    q = torch.tensor([[[1.0, 0.0], [0.0, 1.0]]])
    return q, q.clone(), torch.tensor([[[1.0, 2.0], [3.0, 4.0]]])


def test_fixed_2x2_scaled() -> None:
    q, k, v = _fixed_tensors()
    out, weights = scaled_dot_product_attention(q, k, v)
    expected_weights = torch.tensor([[[0.66976, 0.33024], [0.33024, 0.66976]]])
    expected_out = torch.tensor([[[1.66048, 2.66048], [2.33952, 3.33952]]])

    assert weights.shape == (1, 2, 2)
    assert torch.allclose(weights, expected_weights, atol=1e-4)
    assert torch.allclose(out, expected_out, atol=1e-4)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(1, 2))


def test_fixed_2x2_without_scale() -> None:
    q, k, v = _fixed_tensors()
    out, weights = scaled_dot_product_attention(q, k, v, scale=False)
    expected_weights = torch.tensor([[[0.73106, 0.26894], [0.26894, 0.73106]]])
    expected_out = torch.tensor([[[1.53788, 2.53788], [2.46212, 3.46212]]])

    assert torch.allclose(weights, expected_weights, atol=1e-4)
    assert torch.allclose(out, expected_out, atol=1e-4)


def test_mask_sets_hidden_keys_to_zero() -> None:
    q, k, v = _fixed_tensors()
    mask = torch.tensor([[[True, False], [True, True]]])
    out, weights = scaled_dot_product_attention(q, k, v, mask)

    assert weights[0, 0].tolist() == [1.0, 0.0]
    assert torch.allclose(weights[0, 1], torch.tensor([0.33024, 0.66976]), atol=1e-4)
    assert torch.allclose(out[0, 0], torch.tensor([1.0, 2.0]))
    assert torch.allclose(out[0, 1], torch.tensor([2.33952, 3.33952]), atol=1e-4)


def test_all_masked_row_is_finite() -> None:
    q, k, v = _fixed_tensors()
    mask = torch.zeros(1, 2, 2, dtype=torch.bool)
    out, weights = scaled_dot_product_attention(q, k, v, mask)

    assert torch.isfinite(out).all()
    assert torch.isfinite(weights).all()
    assert torch.allclose(weights, torch.zeros_like(weights))
    assert torch.allclose(out, torch.zeros_like(out))


def test_sinusoidal_position_encoding() -> None:
    pe = sinusoidal_positional_encoding(10, 8)

    assert tuple(pe.shape) == (10, 8)
    assert float(pe.abs().max().item()) <= 1.0
    assert float(pe[0, 0].item()) == 0.0
    assert float(pe[0, 1].item()) == 1.0
    assert not torch.allclose(pe[1], pe[2])


def test_causal_mask_and_combine() -> None:
    causal = causal_mask(3)
    expected = torch.tensor([[True, False, False], [True, True, False], [True, True, True]])
    assert torch.equal(causal, expected)

    key_mask = torch.tensor([[True, True, False]])
    combined = combine_masks(key_mask, causal)
    assert tuple(combined.shape) == (1, 3, 3)
    assert combined[0, 0].tolist() == [True, False, False]
    assert combined[0, 1].tolist() == [True, True, False]
    assert combined[0, 2].tolist() == [True, True, False]
