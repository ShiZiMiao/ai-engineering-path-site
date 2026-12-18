from __future__ import annotations

import pytest
import torch

import practice


def test_attention_shapes() -> None:
    pytest.skip("TODO 1：填形状账本")
    result = practice.attention_shapes()
    assert set(result) == {"x", "q", "k", "v", "scores", "weights", "output"}


def test_scaled_attention_example() -> None:
    pytest.skip("TODO 2：写缩放点积注意力")
    out, weights = practice.scaled_attention_example()
    assert out.shape == weights.shape[:-1] + (2,)
    assert torch.allclose(weights.sum(dim=-1), torch.ones_like(weights.sum(dim=-1)))


def test_multi_head_shapes() -> None:
    pytest.skip("TODO 3：拆/拼多头")
    result = practice.multi_head_shapes()
    assert result["d_head"] == 2
    assert result["params"] == 4 * 8 * 8
    assert result["out"] == (2, 5, 8)


def test_sinusoidal_pe() -> None:
    pytest.skip("TODO 4：写正弦位置编码")
    pe = practice.sinusoidal_pe(8, 8)
    assert tuple(pe.shape) == (8, 8)
    assert float(pe.abs().max().item()) <= 1.0


def test_causal_prefix_diff() -> None:
    pytest.skip("TODO 5：写 causal mask")
    causal_diff, bidirectional_diff = practice.causal_prefix_diff()
    assert causal_diff < 1e-6
    assert bidirectional_diff > 1e-6


def test_block_parameter_count() -> None:
    pytest.skip("TODO 6：组装 pre-LN block")
    assert practice.block_parameter_count() == 106755


def test_bert_gpt_table() -> None:
    pytest.skip("TODO 7：填 BERT/GPT 分工表")
    table = practice.bert_gpt_table()
    assert set(table) == {"BERT", "GPT"}
    assert all(set(row) == {"mask", "objective", "use"} for row in table.values())


def test_long_range_plan() -> None:
    pytest.skip("TODO 8（L3）：设计长程任务")
    assert len(practice.long_range_plan()) >= 3


def test_position_extrapolation_plan() -> None:
    pytest.skip("TODO 9（L3）：设计位置外推实验")
    assert len(practice.position_extrapolation_plan()) >= 3


def test_attention_critique() -> None:
    pytest.skip("TODO 10（L3）：注意力可解释性批判")
    assert len(practice.attention_critique()) >= 2
