"""b03 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any, Sequence


def stage_metric(stage: str) -> str:
    """TODO 1：给 'recall' / 'coarse' / 'fine' / 'rerank' 各返回一个该阶段最该看的指标名。"""
    raise NotImplementedError("TODO 1: stage_metric")


def explain_offline_online_gap() -> list[str]:
    """TODO 2：至少返回三条“离线指标涨了线上未必涨”的原因。"""
    raise NotImplementedError("TODO 2: explain_offline_online_gap")


def bandit_explore_ratio(counts: Sequence[int]) -> float:
    """TODO 3：返回“从未被选过或只选过一次的臂”占全部臂的比例。"""
    raise NotImplementedError("TODO 3: bandit_explore_ratio")


def choose_rerank(candidates: Sequence[str], max_per_category: int, category_by_item: dict[str, int]) -> list[str]:
    """TODO 4：按品类上限去重，保留原顺序；类别不在字典里的商品直接保留。"""
    raise NotImplementedError("TODO 4: choose_rerank")


def describe_gap(report: dict[str, Any]) -> str:
    """TODO 5（选做）：若 recall 阶段命中率明显高于 final，返回 'stage_gap'，否则 'ok'。"""
    raise NotImplementedError("TODO 5: describe_gap")
