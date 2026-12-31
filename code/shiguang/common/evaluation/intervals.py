"""区间估计：二项比例的 Wilson 区间、配对差值点估计与 bootstrap 区间。

seed 与重采样次数只从契约 thresholds 读取（bootstrap_seed / bootstrap_iters / confidence_level / z），
不提供默认值；缺失时报 MetricError。fixtures/ 下全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
"""

from __future__ import annotations

import math
import random
from typing import Any, Sequence

from metrics import MetricError, require_column, require_threshold


def wilson_interval(successes: int, n: int, z: float) -> tuple[float, float]:
    """单个通过率的 Wilson 区间；n<=0 或 successes 越界时报错。"""
    if n <= 0:
        raise MetricError("Wilson 区间要求 n > 0")
    if successes < 0 or successes > n:
        raise MetricError(f"successes={successes} 超出 [0, {n}]")
    p = successes / n
    denominator = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denominator
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def _parse_binary(value: str, field_name: str, row_index: int) -> int:
    text = (value or "").strip()
    if text not in {"0", "1"}:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是 0/1 通过标记")
    return int(text)


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    """线性插值分位数；q 在 [0, 1]。"""
    if not sorted_values:
        raise MetricError("bootstrap 样本为空")
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = q * (len(sorted_values) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def bootstrap_mean_diff(diffs: Sequence[float], seed: int, iters: int, confidence: float) -> tuple[float, float]:
    """对逐样本差值重采样求均值的百分位区间；固定 seed 下完全可复现。"""
    if not diffs:
        raise MetricError("配对差值为空")
    if iters <= 0:
        raise MetricError("thresholds.bootstrap_iters 必须是正整数")
    if not 0.0 < confidence < 1.0:
        raise MetricError("thresholds.confidence_level 必须在 (0, 1) 内")
    rng = random.Random(seed)
    n = len(diffs)
    means = []
    for _ in range(iters):
        total = 0.0
        for _ in range(n):
            total += diffs[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    alpha = 1.0 - confidence
    return _percentile(means, alpha / 2.0), _percentile(means, 1.0 - alpha / 2.0)


def paired_interval(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """读 v1/v2 配对 0/1 通过标记，输出两系统的 Wilson 区间与配对差值 bootstrap 区间。"""
    paired_cols = contract.get("paired_cols")
    if not isinstance(paired_cols, list) or len(paired_cols) != 2:
        raise MetricError("契约缺少 paired_cols（需要 [系统 A 列, 系统 B 列]）")
    col_a, col_b = paired_cols[0], paired_cols[1]
    require_column(rows, col_a)
    require_column(rows, col_b)
    if not rows:
        raise MetricError("输入为空，无法计算配对区间")
    z = require_threshold(contract, "z")
    seed_raw = require_threshold(contract, "bootstrap_seed")
    iters_raw = require_threshold(contract, "bootstrap_iters")
    confidence = require_threshold(contract, "confidence_level")
    seed = int(seed_raw)
    iters = int(iters_raw)
    a = [_parse_binary(row.get(col_a, ""), col_a, i) for i, row in enumerate(rows)]
    b = [_parse_binary(row.get(col_b, ""), col_b, i) for i, row in enumerate(rows)]
    n = len(a)
    a_success = sum(a)
    b_success = sum(b)
    a_low, a_high = wilson_interval(a_success, n, z)
    b_low, b_high = wilson_interval(b_success, n, z)
    b_only = sum(1 for x, y in zip(a, b) if x == 1 and y == 0)  # A 过、B 不过
    c_only = sum(1 for x, y in zip(a, b) if x == 0 and y == 1)  # A 不过、B 过
    diffs = [float(y - x) for x, y in zip(a, b)]
    point = sum(diffs) / n
    low, high = bootstrap_mean_diff(diffs, seed=seed, iters=iters, confidence=confidence)
    return {
        "status": "ok",
        "n": n,
        "z": z,
        "confidence_level": confidence,
        "systems": {
            col_a: {
                "successes": a_success,
                "rate": a_success / n,
                "wilson_low": a_low,
                "wilson_high": a_high,
            },
            col_b: {
                "successes": b_success,
                "rate": b_success / n,
                "wilson_low": b_low,
                "wilson_high": b_high,
            },
        },
        "paired": {
            "diff_definition": f"mean({col_b} - {col_a})",
            "point": point,
            "ci_low": low,
            "ci_high": high,
            "b_only": b_only,
            "c_only": c_only,
            "bootstrap_seed": seed,
            "bootstrap_iters": iters,
        },
        "note": "bootstrap 区间为百分位法；小样本区间宽，区间跨 0 时不能下“有提升/有退化”的结论",
    }


__all__ = [
    "bootstrap_mean_diff",
    "paired_interval",
    "wilson_interval",
]
