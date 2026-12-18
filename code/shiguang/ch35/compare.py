"""P1 受控对比：同切分、同指标、同口径；基线先跑，模型后比。

所有读数只来自 train/val；test 封存到第 36 章。
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from baseline import (
    PriceBaseline,
    benchmark_latency,
    evaluate_price,
    evaluate_risk,
    fit_price_baseline,
    prepare,
    risk_score_one,
    score_risk,
)
from features import T1_FEATURES, T2_FEATURES, FeatureStats, build_matrix, fit_stats
from metrics import mae, mape, p95_abs_error, recall_at_capacity, rmse
from models import make_price_models, make_risk_models, predict_price, predict_score


@dataclass(frozen=True)
class PriceData:
    train_sold: pd.DataFrame
    val_sold: pd.DataFrame
    stats: FeatureStats
    x_train: np.ndarray
    y_train: np.ndarray
    x_val: np.ndarray
    y_val: np.ndarray
    baseline: PriceBaseline
    baseline_val: np.ndarray


@dataclass(frozen=True)
class RiskData:
    train: pd.DataFrame
    val: pd.DataFrame
    stats: FeatureStats
    x_train: np.ndarray
    y_train: np.ndarray
    x_val: np.ndarray
    y_val: np.ndarray
    baseline: PriceBaseline
    baseline_val_scores: np.ndarray


def _sold(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[pd.to_numeric(frame["sold_price"], errors="coerce").notna()].reset_index(drop=True)


def build_price_data(train: pd.DataFrame, val: pd.DataFrame) -> PriceData:
    train_sold = _sold(train)
    val_sold = _sold(val)
    stats = fit_stats(train_sold, "t1")
    x_train = build_matrix(train_sold, "t1", stats).to_numpy(dtype=float)
    x_val = build_matrix(val_sold, "t1", stats).to_numpy(dtype=float)
    y_train = pd.to_numeric(train_sold["sold_price"], errors="coerce").to_numpy(dtype=float)
    y_val = pd.to_numeric(val_sold["sold_price"], errors="coerce").to_numpy(dtype=float)
    baseline = fit_price_baseline(train)
    baseline_val = baseline.predict(prepare(val_sold))
    return PriceData(
        train_sold=train_sold,
        val_sold=val_sold,
        stats=stats,
        x_train=x_train,
        y_train=y_train,
        x_val=x_val,
        y_val=y_val,
        baseline=baseline,
        baseline_val=baseline_val,
    )


def build_risk_data(train: pd.DataFrame, val: pd.DataFrame) -> RiskData:
    baseline = fit_price_baseline(train)
    train_ref = baseline.predict(prepare(train))
    val_ref = baseline.predict(prepare(val))
    stats = fit_stats(train, "t2", train_ref)
    x_train = build_matrix(train, "t2", stats, train_ref).to_numpy(dtype=float)
    x_val = build_matrix(val, "t2", stats, val_ref).to_numpy(dtype=float)
    y_train = pd.to_numeric(train["risk_label"], errors="coerce").fillna(0).to_numpy(dtype=int)
    y_val = pd.to_numeric(val["risk_label"], errors="coerce").fillna(0).to_numpy(dtype=int)
    baseline_val_scores = score_risk(prepare(val), baseline)
    return RiskData(
        train=train,
        val=val,
        stats=stats,
        x_train=x_train,
        y_train=y_train,
        x_val=x_val,
        y_val=y_val,
        baseline=baseline,
        baseline_val_scores=baseline_val_scores,
    )


def benchmark_predict(predict_fn, x: np.ndarray, n: int = 500) -> dict[str, float | int]:
    """单条、CPU、特征已就绪；不含特征查询/网络/序列化。"""
    rows = x[:n]
    for row in rows[:10]:
        predict_fn(row.reshape(1, -1))
    timings: list[float] = []
    for row in rows:
        start = time.perf_counter()
        predict_fn(row.reshape(1, -1))
        timings.append((time.perf_counter() - start) * 1_000.0)
    return {
        "n": len(timings),
        "p50_ms": float(np.percentile(timings, 50)),
        "p95_ms": float(np.percentile(timings, 95)),
    }


def _benchmark_rule(
    frame: pd.DataFrame,
    baseline: PriceBaseline,
    n: int = 500,
) -> dict[str, float | int]:
    rows = prepare(frame).head(n).to_dict("records")
    for row in rows[:10]:
        risk_score_one(row, baseline.predict_one(row))
    timings: list[float] = []
    for row in rows:
        start = time.perf_counter()
        risk_score_one(row, baseline.predict_one(row))
        timings.append((time.perf_counter() - start) * 1_000.0)
    return {
        "n": len(timings),
        "p50_ms": float(np.percentile(timings, 50)),
        "p95_ms": float(np.percentile(timings, 95)),
    }


def run_price_comparison(
    train: pd.DataFrame,
    val: pd.DataFrame,
) -> tuple[list[dict[str, object]], PriceData]:
    data = build_price_data(train, val)
    rows: list[dict[str, object]] = []
    baseline_metrics = evaluate_price(data.val_sold, data.baseline_val)
    baseline_latency = benchmark_latency(prepare(data.val_sold), data.baseline, n=500)
    rows.append(
        {
            "task": "T1",
            "model": "baseline",
            "mae": baseline_metrics["mae"],
            "rmse": baseline_metrics["rmse"],
            "mape": baseline_metrics["mape"],
            "p95": baseline_metrics["p95_abs_error"],
            "p95_ms": baseline_latency["p95_ms"],
            "n": baseline_metrics["n"],
        }
    )
    for name, model in make_price_models().items():
        model.fit(data.x_train, data.y_train)
        pred = predict_price(model, data.x_val)
        metrics = {
            "n": len(data.y_val),
            "mae": mae(data.y_val, pred),
            "rmse": rmse(data.y_val, pred),
            "mape": mape(data.y_val, pred),
            "p95": p95_abs_error(data.y_val, pred),
        }
        latency = benchmark_predict(lambda x: predict_price(model, x), data.x_val, n=500)
        rows.append(
            {
                "task": "T1",
                "model": name,
                "mae": metrics["mae"],
                "rmse": metrics["rmse"],
                "mape": metrics["mape"],
                "p95": metrics["p95"],
                "p95_ms": latency["p95_ms"],
                "n": metrics["n"],
            }
        )
    return rows, data


def run_risk_comparison(
    train: pd.DataFrame,
    val: pd.DataFrame,
) -> tuple[list[dict[str, object]], RiskData]:
    data = build_risk_data(train, val)
    rows: list[dict[str, object]] = []
    baseline_metrics = evaluate_risk(data.val, data.baseline_val_scores)
    baseline_latency = _benchmark_rule(data.val, data.baseline, n=500)
    rows.append(
        {
            "task": "T2",
            "model": "baseline",
            "recall": baseline_metrics["recall_at_capacity"],
            "precision": baseline_metrics["precision_at_capacity"],
            "fp": baseline_metrics["fp"],
            "ap": baseline_metrics["average_precision"],
            "p95_ms": baseline_latency["p95_ms"],
            "n": baseline_metrics["n"],
        }
    )
    for name, model in make_risk_models().items():
        model.fit(data.x_train, data.y_train)
        scores = predict_score(model, data.x_val)
        metrics = evaluate_risk(data.val, scores)
        latency = benchmark_predict(lambda x: predict_score(model, x), data.x_val, n=500)
        rows.append(
            {
                "task": "T2",
                "model": name,
                "recall": metrics["recall_at_capacity"],
                "precision": metrics["precision_at_capacity"],
                "fp": metrics["fp"],
                "ap": metrics["average_precision"],
                "p95_ms": latency["p95_ms"],
                "n": metrics["n"],
            }
        )
    return rows, data


T1_MAE_FACTOR = 0.9
T2_RECALL_GAIN = 0.10
LATENCY_LIMIT_MS = 200.0


def _baseline_row(rows: list[dict[str, object]]) -> dict[str, object]:
    return next(row for row in rows if row["model"] == "baseline")


def select_price_model(rows: list[dict[str, object]]) -> str:
    """按正文规则选 T1 模型；没有模型过线时返回 baseline。"""
    baseline = _baseline_row(rows)
    target = T1_MAE_FACTOR * float(baseline["mae"])
    candidates = [
        row
        for row in rows
        if row["model"] != "baseline"
        and float(row["mae"]) <= target
        and float(row["rmse"]) <= float(baseline["rmse"])
        and float(row["p95"]) <= float(baseline["p95"])
        and float(row["p95_ms"]) < LATENCY_LIMIT_MS
    ]
    if not candidates:
        return "baseline"
    return str(min(candidates, key=lambda row: (float(row["mae"]), float(row["p95_ms"])))["model"])


def select_risk_model(rows: list[dict[str, object]]) -> str:
    """按正文规则选 T2 模型；没有模型过线时返回 baseline。"""
    baseline = _baseline_row(rows)
    target = float(baseline["recall"]) + T2_RECALL_GAIN
    candidates = [
        row
        for row in rows
        if row["model"] != "baseline"
        and float(row["recall"]) >= target
        and float(row["precision"]) >= float(baseline["precision"])
        and float(row["fp"]) <= float(baseline["fp"])
        and float(row["ap"]) >= float(baseline["ap"])
        and float(row["p95_ms"]) < LATENCY_LIMIT_MS
    ]
    if not candidates:
        return "baseline"
    return str(max(candidates, key=lambda row: (float(row["recall"]), -float(row["fp"])))["model"])


def best_primary_price_model(rows: list[dict[str, object]]) -> str:
    """只按主指标挑误差分析对象；不代表最终选型。"""
    candidates = [row for row in rows if row["model"] != "baseline"]
    return str(min(candidates, key=lambda row: float(row["mae"]))["model"])


def best_primary_risk_model(rows: list[dict[str, object]]) -> str:
    """只按主指标挑误差分析对象；不代表最终选型。"""
    candidates = [row for row in rows if row["model"] != "baseline"]
    return str(max(candidates, key=lambda row: float(row["recall"]))["model"])


def _keep_columns(features: tuple[str, ...], group: str, task: str) -> list[str]:
    if group == "model":
        keep = [name for name in features if not name.startswith("model_")]
    elif group == "missing":
        keep = [name for name in features if not name.endswith("_missing")]
    elif group == "usage_box":
        keep = [name for name in features if name not in {"usage_months", "has_box"}]
    elif group == "condition":
        keep = [name for name in features if name != "condition_ord"]
    elif group == "gap" and task == "t2":
        keep = [
            name
            for name in features
            if name
            not in {
                "price_gap_ratio",
                "price_missing",
                "price_invalid",
                "gap_missing",
            }
        ]
    elif group == "seller" and task == "t2":
        keep = [name for name in features if not name.startswith("seller_")]
    elif group == "title" and task == "t2":
        keep = [name for name in features if not name.startswith("title_")]
    else:
        raise ValueError(f"未知消融组：{task}/{group}")
    if not keep:
        raise ValueError(f"消融组 {group} 会删掉所有特征")
    return keep


def ablation_price(
    train: pd.DataFrame,
    val: pd.DataFrame,
    model_name: str,
) -> list[dict[str, object]]:
    data = build_price_data(train, val)
    rows: list[dict[str, object]] = []

    def fit_and_score(columns: list[str]) -> float:
        index = [T1_FEATURES.index(name) for name in columns]
        model = make_price_models()[model_name]
        model.fit(data.x_train[:, index], data.y_train)
        pred = predict_price(model, data.x_val[:, index])
        return mae(data.y_val, pred)

    full = fit_and_score(list(T1_FEATURES))
    rows.append(
        {
            "group": "full",
            "n_features": len(T1_FEATURES),
            "n": len(data.y_val),
            "mae": full,
            "delta": 0.0,
        }
    )
    for group in ("model", "missing", "usage_box", "condition"):
        columns = _keep_columns(T1_FEATURES, group, "t1")
        value = fit_and_score(columns)
        rows.append(
            {
                "group": group,
                "n_features": len(columns),
                "n": len(data.y_val),
                "mae": value,
                "delta": value - full,
            }
        )
    return rows


def ablation_risk(
    train: pd.DataFrame,
    val: pd.DataFrame,
    model_name: str,
) -> list[dict[str, object]]:
    data = build_risk_data(train, val)
    rows: list[dict[str, object]] = []

    def fit_and_score(columns: list[str]) -> float:
        index = [T2_FEATURES.index(name) for name in columns]
        model = make_risk_models()[model_name]
        model.fit(data.x_train[:, index], data.y_train)
        scores = predict_score(model, data.x_val[:, index])
        metrics = evaluate_risk(data.val, scores)
        return float(metrics["recall_at_capacity"])

    full = fit_and_score(list(T2_FEATURES))
    rows.append(
        {
            "group": "full",
            "n_features": len(T2_FEATURES),
            "n": len(data.val),
            "recall": full,
            "delta": 0.0,
        }
    )
    for group in ("gap", "seller", "title", "model"):
        columns = _keep_columns(T2_FEATURES, group, "t2")
        value = fit_and_score(columns)
        rows.append(
            {
                "group": group,
                "n_features": len(columns),
                "n": len(data.val),
                "recall": value,
                "delta": value - full,
            }
        )
    return rows


def capacity_sweep(
    scores: np.ndarray,
    labels: np.ndarray,
    fractions: tuple[float, ...],
) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for frac in fractions:
        capacity = max(1, int(round(frac * len(labels))))
        at_capacity = recall_at_capacity(labels, scores, capacity)
        rows.append(
            {
                "capacity_frac": frac,
                "capacity": float(capacity),
                "recall": float(at_capacity["recall"]),
                "precision": float(at_capacity["precision"]),
                "fp": float(at_capacity["fp"]),
            }
        )
    return rows
