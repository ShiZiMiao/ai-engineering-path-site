from __future__ import annotations

import torch

from moe import TopKMoE, active_parameters, count_parameters


def test_top1_forward_shape_and_counts() -> None:
    torch.manual_seed(1)
    moe = TopKMoE(d_model=16, d_ff=32, n_experts=4, top_k=1)
    output = moe(torch.randn(2, 5, 16))
    assert tuple(output.output.shape) == (2, 5, 16)
    assert tuple(output.expert_ids.shape) == (2, 5, 1)
    assert sum(output.routing_counts) == 2 * 5
    assert len(output.routing_counts) == 4
    assert torch.allclose(output.gates.sum(dim=-1), torch.ones(2, 5), atol=1e-6)


def test_active_parameters_less_than_total() -> None:
    moe = TopKMoE(d_model=16, d_ff=32, n_experts=4, top_k=1)
    total = count_parameters(moe)
    active = active_parameters(moe)
    assert 0 < active < total
    assert active == count_parameters(moe.router) + count_parameters(moe.experts[0])


def test_top2_uses_more_active_parameters() -> None:
    top1 = TopKMoE(d_model=16, d_ff=32, n_experts=4, top_k=1)
    top2 = TopKMoE(d_model=16, d_ff=32, n_experts=4, top_k=2)
    assert active_parameters(top2) > active_parameters(top1)
