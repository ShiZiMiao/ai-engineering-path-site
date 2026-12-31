"""b09 因果入门（L2 范围）：DID 与预趋势检查。

合成观察性夹具，不是数据集；不用于业务读数、不进入案例圣经。
DID = 处理组前后差 − 对照组前后差；本文件在合成面板上实现 DID、预趋势检查与朴素比较对照。
ITS 最小分段回归与倾向得分 IPW 只保留 L1 概念与 L3 选做，不在本文件、不进 L2 统一验收。
"""

from __future__ import annotations

from typing import Any, Sequence

from data import OBS_EFFECT, PRETREND_WARNING_THRESHOLD


def _mean(values: Sequence[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


def did_estimate(
    rows: Sequence[dict[str, Any]],
    pre_field: str = "pre2",
    post_field: str = "post",
) -> dict[str, Any]:
    """DID 估计：处理组（post − pre）减对照组（post − pre）；返回两期均值、估计与预趋势差。"""
    treated = [row for row in rows if int(row["treated"]) == 1]
    control = [row for row in rows if int(row["treated"]) == 0]
    if not treated or not control:
        raise ValueError("处理组与对照组都必须非空")
    treated_pre = _mean([int(row[pre_field]) for row in treated])
    treated_post = _mean([int(row[post_field]) for row in treated])
    control_pre = _mean([int(row[pre_field]) for row in control])
    control_post = _mean([int(row[post_field]) for row in control])
    did = (treated_post - treated_pre) - (control_post - control_pre)
    return {
        "treated_n": len(treated),
        "control_n": len(control),
        "treated_pre": treated_pre,
        "treated_post": treated_post,
        "control_pre": control_pre,
        "control_post": control_post,
        "treated_change": treated_post - treated_pre,
        "control_change": control_post - control_pre,
        "did": did,
    }


def pretrend_check(
    rows: Sequence[dict[str, Any]],
    pre1_field: str = "pre1",
    pre2_field: str = "pre2",
    threshold: float = PRETREND_WARNING_THRESHOLD,
) -> dict[str, Any]:
    """平行趋势预检查：用干预前两期（pre1 → pre2）的变化差判断是否已出现趋势分歧。"""
    treated = [row for row in rows if int(row["treated"]) == 1]
    control = [row for row in rows if int(row["treated"]) == 0]
    if not treated or not control:
        raise ValueError("处理组与对照组都必须非空")
    treated_pre1 = _mean([int(row[pre1_field]) for row in treated])
    treated_pre2 = _mean([int(row[pre2_field]) for row in treated])
    control_pre1 = _mean([int(row[pre1_field]) for row in control])
    control_pre2 = _mean([int(row[pre2_field]) for row in control])
    pretrend_diff = (treated_pre2 - treated_pre1) - (control_pre2 - control_pre1)
    warning = abs(pretrend_diff) > threshold
    return {
        "treated_pre1": treated_pre1,
        "treated_pre2": treated_pre2,
        "control_pre1": control_pre1,
        "control_pre2": control_pre2,
        "pretrend_diff": pretrend_diff,
        "threshold": threshold,
        "parallel_trend_warning": warning,
        "reason": "干预前两组趋势已明显分歧，平行趋势存疑" if warning else "干预前两组趋势接近",
    }


def naive_post_compare(rows: Sequence[dict[str, Any]], post_field: str = "post") -> dict[str, Any]:
    """朴素比较：只看干预后两组均值差，不控制基线/分层，容易受混杂影响。"""
    treated = [row for row in rows if int(row["treated"]) == 1]
    control = [row for row in rows if int(row["treated"]) == 0]
    if not treated or not control:
        raise ValueError("处理组与对照组都必须非空")
    treated_post = _mean([int(row[post_field]) for row in treated])
    control_post = _mean([int(row[post_field]) for row in control])
    return {
        "treated_post": treated_post,
        "control_post": control_post,
        "naive_diff": treated_post - control_post,
        "note": "未控制基线差异与分层构成，只作对照，不作因果结论",
    }


def naive_stratified(
    rows: Sequence[dict[str, Any]],
    strat_key: str = "segment",
    post_field: str = "post",
) -> dict[str, Any]:
    """观察性面板的辛普森式反转对照：池化两组均值差 vs 分层内两组均值差。"""
    pooled = naive_post_compare(rows, post_field=post_field)
    layer_names = sorted({str(row[strat_key]) for row in rows})
    layers: list[dict[str, Any]] = []
    for layer in layer_names:
        subset = [row for row in rows if str(row[strat_key]) == layer]
        result = naive_post_compare(subset, post_field=post_field)
        layers.append({"layer": layer, **result})
    layer_signs = {(float(layer["naive_diff"]) > 0.0) - (float(layer["naive_diff"]) < 0.0) for layer in layers}
    pooled_sign = (float(pooled["naive_diff"]) > 0.0) - (float(pooled["naive_diff"]) < 0.0)
    reversal = pooled_sign != 0 and layer_signs == {pooled_sign * -1} and len(layers) >= 2
    return {
        "key": strat_key,
        "pooled": pooled,
        "layers": layers,
        "reversal": reversal,
        "note": "低基线层更多被处理时，合并均值差会被构成差异主导（辛普森式反转）；应按层看或控制混杂",
    }


def evaluate_causal(observational: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """在合成观察性面板上分别跑平行趋势与预趋势违例两种场景。"""
    scenarios: dict[str, Any] = {}
    for scenario in ("parallel", "violation"):
        rows = [row for row in observational if row["scenario"] == scenario]
        if not rows:
            continue
        scenarios[scenario] = {
            "n": len(rows),
            "did": did_estimate(rows),
            "pretrend": pretrend_check(rows),
            "naive": naive_post_compare(rows),
            "naive_strata": naive_stratified(rows),
        }
    return {
        "true_effect": OBS_EFFECT,
        "scenarios": scenarios,
        "note": "DID 依赖平行趋势；预趋势违例时 DID 估计会偏离真实效应，不能硬报因果；不能替代随机实验",
    }


__all__ = [
    "did_estimate",
    "evaluate_causal",
    "naive_post_compare",
    "naive_stratified",
    "pretrend_check",
]
