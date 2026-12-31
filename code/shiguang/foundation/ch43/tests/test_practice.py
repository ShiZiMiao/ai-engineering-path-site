from __future__ import annotations

import pytest
import torch

import practice


def test_shape_ledger() -> None:
    pytest.skip("TODO 1：填形状账本")
    result = practice.shape_ledger()
    assert set(result) == {"ids", "mask", "embedding", "hidden", "logits"}
    assert len(result["ids"]) == 2
    assert len(result["mask"]) == 2
    assert len(result["embedding"]) == 3
    assert len(result["hidden"]) == 3
    assert len(result["logits"]) == 2
    assert result["logits"][1] == 3


def test_encode_pad_batch() -> None:
    pytest.skip("TODO 1b：写 encode + pad_batch")
    ids, lengths, mask = practice.encode_pad_batch()
    assert len(ids) == 2 and len(ids[0]) == 4
    assert lengths == [2, 4]
    assert mask[0] == [True, True, False, False]
    assert mask[1] == [True, True, True, True]


def test_rnn_vs_lstm() -> None:
    pytest.skip("TODO 2：记录 RNN/LSTM 参数量")
    rnn, lstm = practice.rnn_vs_lstm()
    assert 0 < rnn < lstm


def test_manual_cell_matches() -> None:
    pytest.skip("TODO 3：手写 cell 与 nn.RNNCell 对照")
    assert practice.manual_cell_matches() is True


def test_masked_mean_contrast() -> None:
    pytest.skip("TODO 4：实现 masked_mean 并对照 no-mask")
    h_all = torch.tensor([[[1.0, 1.0], [3.0, 3.0], [9.0, 9.0]]])
    mask = torch.tensor([[True, True, False]])
    pooled = practice.masked_mean_contrast(h_all, mask)
    assert torch.allclose(pooled, torch.tensor([[2.0, 2.0]]))


def test_span_f1_example() -> None:
    pytest.skip("TODO 5：手算 span P/R/F1")
    result = practice.span_f1_example()
    assert {"precision", "recall", "f1", "tp", "fp", "fn"} <= set(result)
    assert 0.0 <= float(result["f1"]) <= 1.0


def test_rouge_l_example() -> None:
    pytest.skip("TODO 6：手算 ROUGE-L")
    result = practice.rouge_l_example()
    assert {"precision", "recall", "f1"} == set(result)
    assert 0.0 <= float(result["f1"]) <= 1.0


def test_task_map() -> None:
    pytest.skip("TODO 7：填三任务地图")
    result = practice.task_map()
    assert set(result) == {"分类", "NER", "摘要"}
    assert all(isinstance(value, str) and value for value in result.values())


def test_manual_bptt_gradients() -> None:
    pytest.skip("TODO 8（L3）：手写 BPTT")
    assert practice.manual_bptt_gradients() is not None


def test_summary_critique() -> None:
    pytest.skip("TODO 9（L3）：摘要评测批判")
    result = practice.summary_critique()
    assert isinstance(result, list)
    assert len(result) >= 2
    assert all(isinstance(item, str) and item for item in result)
