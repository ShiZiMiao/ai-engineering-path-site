from __future__ import annotations

import pytest
import torch

import practice
from bpe import BPETokenizer


def _tiny_tokenizer() -> BPETokenizer:
    """给 practice 测试用的真实 tokenizer；不要传 None。"""
    return BPETokenizer().train(
        ["机械键盘 机械键盘 蓝牙耳机"],
        vocab_size=32,
        min_frequency=1,
    )


def test_count_pairs() -> None:
    pytest.skip("TODO 1：实现 count_pairs")
    result = practice.count_pairs(["机械键盘 机械键盘"])
    assert result[("机", "械")] == 2


def test_merge_pair() -> None:
    pytest.skip("TODO 2：实现 merge_pair")
    assert practice.merge_pair(("机", "械", "键", "盘</w>"), ("机", "械")) == (
        "机械",
        "键",
        "盘</w>",
    )


def test_bpe_tokenize() -> None:
    pytest.skip("TODO 3：实现 BPE 切分")
    assert practice.bpe_tokenize(_tiny_tokenizer(), "机械键盘")


def test_round_trip() -> None:
    pytest.skip("TODO 4：实现 decode")
    assert practice.bpe_round_trip(_tiny_tokenizer(), "机械键盘") == "机械键盘"


def test_char_vs_bpe_counts() -> None:
    pytest.skip("TODO 5：对照字符数与 token 数")
    chars, tokens = practice.char_vs_bpe_counts(_tiny_tokenizer(), "机械键盘")
    assert chars == 4
    assert tokens > 0


def test_cosine_similarity() -> None:
    pytest.skip("TODO 6：实现 cosine_similarity")
    left = torch.tensor([1.0, 0.0])
    right = torch.tensor([1.0, 0.0])
    assert abs(practice.cosine_similarity(left, right) - 1.0) < 1e-6


@pytest.mark.network
def test_hf_token_count() -> None:
    pytest.skip("TODO 7：加载 HF tokenizer")
    assert practice.hf_token_count("Qwen/Qwen2.5-0.5B", "机械键盘", "main") > 0


@pytest.mark.network
def test_model_card_fields() -> None:
    pytest.skip("TODO 8：读模型卡")
    assert practice.model_card_fields("ckiplab/bert-tiny-chinese", "main")


def test_byte_level_plan() -> None:
    pytest.skip("TODO 9（L3）：设计 byte-level BPE")
    assert len(practice.byte_level_plan()) >= 3


def test_tokenizers_training_plan() -> None:
    pytest.skip("TODO 10（L3）：训练一个 tokenizer")
    assert len(practice.tokenizers_training_plan()) >= 3


def test_supply_chain_checklist() -> None:
    pytest.skip("TODO 11（L3）：写供应链清单")
    assert len(practice.supply_chain_checklist()) >= 3


def test_context_probe_plan() -> None:
    pytest.skip("TODO 12（L3）：设计上下文探针")
    assert len(practice.context_probe_plan()) >= 3
