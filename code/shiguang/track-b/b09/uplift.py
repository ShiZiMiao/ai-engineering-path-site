"""b09 双模型差分 uplift（L2 范围）：分别拟合处理/对照结局模型，预测差值作为 uplift。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
uplift 建模回答“对谁有效”，不是替代随机实验；分位/十分位观测增量必须在
随机对照或留出数据上核对。四类单位（persuadables / sure things / lost causes /
sleeping dogs）只是教学概念。
"""

from __future__ import annotations

from typing import Any, Sequence

import stats
from data import SEGMENTS

UPLIFT_FEATURES = ["is_high_base", "is_high_intent", "is_core"]


def encode_units(units: Sequence[dict[str, Any]]) -> list[list[float]]:
    """把单位字段编码为 uplift 特征：截距 + 分层 + 分群（不把 day 放进模型）。"""
    rows: list[list[float]] = []
    for unit in units:
        rows.append(
            [
                1.0,
                1.0 if unit["stratum"] == "high_base" else 0.0,
                1.0 if unit["segment"] == "high_intent" else 0.0,
                1.0 if unit["segment"] == "core" else 0.0,
            ]
        )
    return rows


def fit_uplift_models(
    train_units: Sequence[dict[str, Any]],
    l2: float = 0.05,
    learning_rate: float = 0.3,
    steps: int = 500,
    sample_weights: Sequence[float] | None = None,
) -> dict[str, Any]:
    """双模型差分：处理组与对照组分别拟合逻辑回归结局模型。"""
    control = [unit for unit in train_units if unit["bucket"] == "control"]
    treatment = [unit for unit in train_units if unit["bucket"] == "treatment"]
    if not control or not treatment:
        raise ValueError("训练段对照组与处理组都必须非空")
    if sample_weights is not None:
        weights = {str(unit["unit_id"]): float(weight) for unit, weight in zip(train_units, sample_weights)}
        control_weights = [weights[str(unit["unit_id"])] for unit in control]
        treatment_weights = [weights[str(unit["unit_id"])] for unit in treatment]
    else:
        control_weights = None
        treatment_weights = None
    control_fit = stats.logistic_fit(
        encode_units(control),
        [int(unit["conversion"]) for unit in control],
        l2=l2,
        learning_rate=learning_rate,
        steps=steps,
        sample_weights=control_weights,
    )
    treatment_fit = stats.logistic_fit(
        encode_units(treatment),
        [int(unit["conversion"]) for unit in treatment],
        l2=l2,
        learning_rate=learning_rate,
        steps=steps,
        sample_weights=treatment_weights,
    )
    return {
        "features": UPLIFT_FEATURES,
        "control_model": control_fit,
        "treatment_model": treatment_fit,
        "train_n": len(train_units),
        "train_control_n": len(control),
        "train_treatment_n": len(treatment),
    }


def predict_uplift(units: Sequence[dict[str, Any]], models: dict[str, Any]) -> list[float]:
    """预测 uplift：处理模型概率 − 对照模型概率。"""
    encoded = encode_units(units)
    control_prob = stats.logistic_predict(encoded, models["control_model"]["weights"])
    treatment_prob = stats.logistic_predict(encoded, models["treatment_model"]["weights"])
    return [float(t - c) for t, c in zip(treatment_prob, control_prob)]


def quantile_report(
    units: Sequence[dict[str, Any]],
    scores: Sequence[float],
    n_bins: int = 10,
) -> list[dict[str, Any]]:
    """按 uplift 排序分位：每桶的观测增量 = 处理组转化率 − 对照组转化率。"""
    if len(units) != len(scores):
        raise ValueError("units 与 scores 长度必须一致")
    if n_bins <= 0:
        raise ValueError("n_bins must be > 0")
    order = sorted(range(len(units)), key=lambda index: -float(scores[index]))
    bins: list[dict[str, Any]] = []
    size = max(len(order) // n_bins, 1)
    for bin_index in range(n_bins):
        start = bin_index * size
        end = len(order) if bin_index == n_bins - 1 else min((bin_index + 1) * size, len(order))
        members = [units[index] for index in order[start:end]]
        if not members:
            continue
        control = [int(unit["conversion"]) for unit in members if unit["bucket"] == "control"]
        treatment = [int(unit["conversion"]) for unit in members if unit["bucket"] == "treatment"]
        control_rate = sum(control) / len(control) if control else None
        treatment_rate = sum(treatment) / len(treatment) if treatment else None
        observed = treatment_rate - control_rate if treatment_rate is not None and control_rate is not None else None
        high_intent_share = sum(1 for unit in members if unit["segment"] == "high_intent") / len(members)
        bins.append(
            {
                "bin": bin_index + 1,
                "n": len(members),
                "mean_predicted_uplift": sum(float(scores[index]) for index in order[start:end]) / len(members),
                "control_n": len(control),
                "treatment_n": len(treatment),
                "control_rate": control_rate,
                "treatment_rate": treatment_rate,
                "observed_uplift": observed,
                "high_intent_share": high_intent_share,
            }
        )
    return bins


def top_decile_summary(bins: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """最高 uplift 分位摘要：预测均值、观测增量、高分群占比。"""
    if not bins:
        raise ValueError("bins 不能为空")
    top = bins[0]
    removal = bins[-1]
    return {
        "top_bin": top["bin"],
        "top_n": top["n"],
        "top_mean_predicted_uplift": top["mean_predicted_uplift"],
        "top_observed_uplift": top["observed_uplift"],
        "top_high_intent_share": top["high_intent_share"],
        "bottom_observed_uplift": removal["observed_uplift"],
        "bottom_high_intent_share": removal["high_intent_share"],
        "spread": (
            top["observed_uplift"] - removal["observed_uplift"]
            if top["observed_uplift"] is not None and removal["observed_uplift"] is not None
            else None
        ),
    }


def evaluate_uplift(
    train_units: Sequence[dict[str, Any]],
    eval_units: Sequence[dict[str, Any]],
    n_bins: int = 10,
) -> dict[str, Any]:
    """训练段拟合双模型、评估段按 uplift 分位看观测增量（评估只用留出/随机对照段）。"""
    models = fit_uplift_models(train_units)
    scores = predict_uplift(eval_units, models)
    bins = quantile_report(eval_units, scores, n_bins=n_bins)
    summary = top_decile_summary(bins)
    control = [int(unit["conversion"]) for unit in eval_units if unit["bucket"] == "control"]
    treatment = [int(unit["conversion"]) for unit in eval_units if unit["bucket"] == "treatment"]
    average_effect = sum(treatment) / len(treatment) - sum(control) / len(control)
    segments: dict[str, Any] = {}
    for segment in SEGMENTS:
        subset = [unit for unit in eval_units if unit["segment"] == segment]
        subset_scores = [score for unit, score in zip(eval_units, scores) if unit["segment"] == segment]
        if subset:
            subset_bins = quantile_report(subset, subset_scores, n_bins=2)
            segments[segment] = {
                "n": len(subset),
                "mean_predicted_uplift": sum(subset_scores) / len(subset_scores),
                "observed_uplift": _observed_uplift(subset),
                "top_half": subset_bins[0] if subset_bins else None,
            }
    return {
        "features": UPLIFT_FEATURES,
        "train_n": len(train_units),
        "eval_n": len(eval_units),
        "average_effect": average_effect,
        "models": models,
        "bins": bins,
        "summary": summary,
        "segments": segments,
        "note": "双模型差分是教学最小实现；评估必须在随机对照/留出数据上核对观测增量，不替代因果实验",
    }


def _observed_uplift(units: Sequence[dict[str, Any]]) -> float:
    treatment = [int(unit["conversion"]) for unit in units if unit["bucket"] == "treatment"]
    control = [int(unit["conversion"]) for unit in units if unit["bucket"] == "control"]
    if not treatment or not control:
        return 0.0
    return float(sum(treatment) / len(treatment) - sum(control) / len(control))


__all__ = [
    "UPLIFT_FEATURES",
    "encode_units",
    "evaluate_uplift",
    "fit_uplift_models",
    "predict_uplift",
    "quantile_report",
    "top_decile_summary",
]
