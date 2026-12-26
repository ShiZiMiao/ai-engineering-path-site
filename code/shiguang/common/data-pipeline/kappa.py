"""raw agreement 与 Cohen's kappa（名义类别）。

输入双标表两列：rater1 / rater2（标注员写作“甲/乙”或“标注员 1/2”）。
fixtures/ 里的双标表是**测试夹具/构造示例，不是数据集**，不用于业务读数。
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence


def raw_agreement(a: Sequence[str], b: Sequence[str]) -> float:
    if len(a) != len(b):
        raise ValueError("两位标注员的条数必须一致")
    if not a:
        raise ValueError("双标表为空")
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> dict[str, Any]:
    if len(a) != len(b):
        raise ValueError("两位标注员的条数必须一致")
    if not a:
        raise ValueError("双标表为空")
    n = len(a)
    categories = sorted(set(a) | set(b))
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    count_a = Counter(a)
    count_b = Counter(b)
    expected = sum((count_a[c] / n) * (count_b[c] / n) for c in categories)
    if abs(1.0 - expected) < 1e-12:
        return {
            "n": n,
            "categories": categories,
            "raw_agreement": observed,
            "p_e": expected,
            "kappa": None,
            "note": "skip: p_e 接近 1（几乎所有样本都在同一类），kappa 无定义",
            "contingency": _contingency(a, b, categories),
            "marginals": {"rater1": dict(count_a), "rater2": dict(count_b)},
        }
    kappa = (observed - expected) / (1.0 - expected)
    return {
        "n": n,
        "categories": categories,
        "raw_agreement": observed,
        "p_e": expected,
        "kappa": kappa,
        "note": "kappa 已扣除碰巧一致；低 raw agreement 或极端类别分布下要结合混淆矩阵看",
        "contingency": _contingency(a, b, categories),
        "marginals": {"rater1": dict(count_a), "rater2": dict(count_b)},
    }


def _contingency(a: Sequence[str], b: Sequence[str], categories: list[str]) -> dict[str, dict[str, int]]:
    table = {ca: {cb: 0 for cb in categories} for ca in categories}
    for x, y in zip(a, b):
        table[x][y] += 1
    return table


def agreement_rate(a: Sequence[str], b: Sequence[str]) -> dict[str, Any]:
    return cohen_kappa(a, b)
