from __future__ import annotations

import torch
import torch.nn.functional as F

from attention import MultiHeadSelfAttention, scaled_dot_product_attention
from model import count_parameters


def test_shapes_and_parameter_count() -> None:
    torch.manual_seed(0)
    module = MultiHeadSelfAttention(d_model=8, n_heads=2, dropout=0.0)
    module.eval()
    x = torch.randn(2, 5, 8)
    out, weights = module(x)

    assert tuple(out.shape) == (2, 5, 8)
    assert tuple(weights.shape) == (2, 2, 5, 5)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(2, 2, 5))
    assert count_parameters(module) == 4 * 8 * 8


def test_each_head_matches_sdpa() -> None:
    torch.manual_seed(0)
    module = MultiHeadSelfAttention(d_model=8, n_heads=2, dropout=0.0)
    module.eval()
    x = torch.randn(2, 5, 8)

    q = module.w_q(x).reshape(2, 5, 2, 4).transpose(1, 2)
    k = module.w_k(x).reshape(2, 5, 2, 4).transpose(1, 2)
    v = module.w_v(x).reshape(2, 5, 2, 4).transpose(1, 2)

    reference = F.scaled_dot_product_attention(q, k, v)
    manual = torch.stack(
        [scaled_dot_product_attention(q[:, head], k[:, head], v[:, head])[0] for head in range(2)],
        dim=1,
    )
    assert torch.allclose(manual, reference, atol=1e-6)
