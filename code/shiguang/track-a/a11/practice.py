"""A11 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Any


def ledger_consistent(ledger: dict[str, Any]) -> bool:
    """TODO 1：核对台账恒等式（raw−clean=sum(dropped.clean)；clean−dedup_exact=dropped.exact_dedup；
    dedup_exact−dedup_near=dropped.near_dedup；dedup_near=final=sum(split)）。"""
    raise NotImplementedError("TODO 1: ledger_consistent")


def agreement_and_kappa(rater1: list[str], rater2: list[str]) -> dict[str, Any]:
    """TODO 2：返回 raw agreement 与 Cohen's kappa（可直接调用公共源 kappa.py；输入须含至少两类标签）。"""
    raise NotImplementedError("TODO 2: agreement_and_kappa")


def arbitrate(rater1: str, rater2: str, rule: str = "争议升级人工") -> str:
    """TODO 3：按仲裁规则返回最终标签；两人一致时直接返回该标签。"""
    raise NotImplementedError("TODO 3: arbitrate")


def null_role_names(contract: dict[str, Any]) -> list[str]:
    """TODO 4：返回派生视图契约里为 null 的角色名（time_col/text_col/label_col/split_col）。"""
    raise NotImplementedError("TODO 4: null_role_names")
