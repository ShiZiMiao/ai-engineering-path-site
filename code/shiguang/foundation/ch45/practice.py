"""第 9 章练习 TODO：BPE、token 计数、embedding 余弦与 HuggingFace 检查。

`tests/test_practice.py` 默认跳过这些测试；做完一个 TODO，删掉对应 skip，
再跑 `pytest`。L3 的 TODO 9–12 不计入统一验收。
"""

from __future__ import annotations

from typing import Sequence


def count_pairs(texts: Sequence[str]) -> dict[tuple[str, str], int]:
    """TODO 1：统计 `</w>` 结尾的相邻符号对，按文本出现次数加权。"""
    raise NotImplementedError("TODO 1：实现 count_pairs")


def merge_pair(word: Sequence[str], pair: tuple[str, str]) -> tuple[str, ...]:
    """TODO 2：把单词内所有相邻 pair 合并成一个符号。"""
    raise NotImplementedError("TODO 2：实现 merge_pair")


def bpe_tokenize(tokenizer, text: str) -> list[str]:
    """TODO 3：按 tokenizer.merges 的顺序切分一条文本。"""
    raise NotImplementedError("TODO 3：实现 encode 的切分步骤")


def bpe_round_trip(tokenizer, text: str) -> str:
    """TODO 4：encode 后再 decode，返回还原文本。"""
    raise NotImplementedError("TODO 4：实现 decode")


def char_vs_bpe_counts(tokenizer, text: str) -> tuple[int, int]:
    """TODO 5：返回 (字符数, BPE token 数)。"""
    raise NotImplementedError("TODO 5：对照字符数与 token 数")


def cosine_similarity(left, right) -> float:
    """TODO 6：用 torch 计算两个向量的余弦相似度。"""
    raise NotImplementedError("TODO 6：实现 cosine_similarity")


def hf_token_count(model_id: str, text: str, revision: str) -> int:
    """TODO 7（联网）：加载 tokenizer，返回 text 的 token 数。"""
    raise NotImplementedError("TODO 7：加载 HF tokenizer 并计数")


def model_card_fields(model_id: str, revision: str) -> dict[str, str]:
    """TODO 8（联网）：返回模型卡的 license/language/任务等字段。"""
    raise NotImplementedError("TODO 8：读模型卡字段")


def byte_level_plan() -> list[str]:
    """TODO 9（L3）：写 byte-level BPE 的预切分、字节回退与验证步骤。"""
    raise NotImplementedError("TODO 9（L3，可选）：设计 byte-level BPE")


def tokenizers_training_plan() -> list[str]:
    """TODO 10（L3）：写用 `tokenizers` 训练 BPE 的数据、词表大小与检查项。"""
    raise NotImplementedError("TODO 10（L3，可选）：训练一个 tokenizer")


def supply_chain_checklist() -> list[str]:
    """TODO 11（L3）：写引入 HF 模型前的供应链检查清单。"""
    raise NotImplementedError("TODO 11（L3，可选）：写供应链清单")


def context_probe_plan() -> list[str]:
    """TODO 12（L3）：写“同一个词在不同句子向量不同”的最小实验。"""
    raise NotImplementedError("TODO 12（L3，可选）：设计上下文探针")
