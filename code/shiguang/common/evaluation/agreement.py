"""raw agreement 与 Cohen's kappa（名义类别，供 judge 与人工双标一致性演示）。

fixtures/ 下的双标表是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
标注员用“甲/乙”或“标注员 1/2”，不写真实标注团队。
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence

from metrics import MetricError, require_column


def raw_agreement(a: Sequence[str], b: Sequence[str]) -> float:
    if len(a) != len(b):
        raise MetricError("两位标注员的条数必须一致")
    if not a:
        raise MetricError("双标表为空")
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> dict[str, Any]:
    if len(a) != len(b):
        raise MetricError("两位标注员的条数必须一致")
    if not a:
        raise MetricError("双标表为空")
    if any((x or "").strip() == "" for x in a) or any((y or "").strip() == "" for y in b):
        raise MetricError("存在空标签，无法计算一致率与 kappa")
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
            "disagreements": n - sum(1 for x, y in zip(a, b) if x == y),
            "note": "skip: p_e 接近 1（几乎所有样本都在同一类），kappa 无定义",
            "contingency": contingency_table(a, b, categories),
            "marginals": {"rater1": dict(count_a), "rater2": dict(count_b)},
        }
    kappa = (observed - expected) / (1.0 - expected)
    return {
        "n": n,
        "categories": categories,
        "raw_agreement": observed,
        "p_e": expected,
        "kappa": kappa,
        "disagreements": n - sum(1 for x, y in zip(a, b) if x == y),
        "note": "kappa 已扣除碰巧一致；raw agreement 高而 kappa 低说明类别分布高度集中，低一致时先修评分细则与锚点样本",
        "contingency": contingency_table(a, b, categories),
        "marginals": {"rater1": dict(count_a), "rater2": dict(count_b)},
    }


def contingency_table(a: Sequence[str], b: Sequence[str], categories: list[str]) -> dict[str, dict[str, int]]:
    table = {ca: {cb: 0 for cb in categories} for ca in categories}
    for x, y in zip(a, b):
        table[x][y] += 1
    return table


def dual_label_agreement(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """按契约的角色映射读双标表，计算并返回一致率与 kappa。"""
    annotator_cols = contract.get("annotator_cols")
    if not isinstance(annotator_cols, list) or len(annotator_cols) != 2:
        raise MetricError("契约缺少 annotator_cols（需要两位标注员的列名）")
    col_a, col_b = annotator_cols[0], annotator_cols[1]
    require_column(rows, col_a)
    require_column(rows, col_b)
    allowed = (contract.get("allowed_values") or {}).get(col_a)
    if allowed is not None:
        allowed_set = {str(item) for item in allowed}
        for i, row in enumerate(rows):
            for col in (col_a, col_b):
                value = (row.get(col) or "").strip()
                if value not in allowed_set:
                    raise MetricError(f"第 {i + 1} 行 {col}={row.get(col)!r} 不在允许取值 {sorted(allowed_set)}")
    a = [(row.get(col_a) or "").strip() for row in rows]
    b = [(row.get(col_b) or "").strip() for row in rows]
    result = cohen_kappa(a, b)
    result["annotator_cols"] = [col_a, col_b]
    result["status"] = "ok" if result["kappa"] is not None else "skip"
    if result["kappa"] is None:
        result["skip_reason"] = result["note"]
    return result


__all__ = [
    "cohen_kappa",
    "contingency_table",
    "dual_label_agreement",
    "raw_agreement",
]
