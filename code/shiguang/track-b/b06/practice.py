"""b06 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Sequence


def normalize_query(text: str) -> str:
    """TODO 1：归一化：转小写、去首尾空白、把连续空白压成一个空格。"""
    raise NotImplementedError("TODO 1: normalize_query")


def expand_synonyms(tokens: Sequence[str], synonyms: dict[str, list[str]]) -> list[str]:
    """TODO 2：同义词/别名扩展：保留原 token；对每个 token 把 synonyms 里的额外短语按空白切成 token，去重后追加。"""
    raise NotImplementedError("TODO 2: expand_synonyms")


def bm25_idf(n_docs: int, df: int) -> float:
    """TODO 3：BM25 的 IDF：log((N - df + 0.5) / (df + 0.5) + 1.0)。"""
    raise NotImplementedError("TODO 3: bm25_idf")


def position_weight(position: int, decay: float = 0.85) -> float:
    """TODO 4：位置权重（曝光/被看到概率随名次衰减）：返回 decay ** (position - 1)。"""
    raise NotImplementedError("TODO 4: position_weight")


def discounted_gain(gain: float, rank: int) -> float:
    """TODO 5：单条结果的折损增益：gain / log2(rank + 1)，rank 从 1 开始。"""
    raise NotImplementedError("TODO 5: discounted_gain")
