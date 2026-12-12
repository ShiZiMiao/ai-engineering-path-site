"""一次性 test 评测：只评 T1；T2 保留 val 结论，test 未开箱。

test 只在 `freeze.json` 存在且 hash 匹配时运行；结果写
`reports/test_run.json`，由 `report.py` 生成 `REPORT.md`。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from artifacts import PriceBundle, model_latency
from baseline import parse_price, prepare
from features import build_matrix
from metrics import mae, mape, p95_abs_error, rmse
from models import predict_price
from p1config import LATENCY_LIMIT_MS, SEED


@dataclass(frozen=True)
class BootstrapResult:
    mean_diff: float
    low: float
    high: float
    n_boot: int


def paired_bootstrap_mae_diff(
    y_true: np.ndarray,
    pred_a: np.ndarray,
    pred_b: np.ndarray,
    n_boot: int = 2_000,
    seed: int = SEED,
) -> BootstrapResult:
    """配对 bootstrap：同一批行上，MAE(a) − MAE(b) 的 95% 区间。"""
    y = np.asarray(y_true, dtype=float)
    a = np.asarray(pred_a, dtype=float)
    b = np.asarray(pred_b, dtype=float)
    if not (len(y) == len(a) == len(b)):
        raise ValueError("y_true 与两组预测长度不一致")
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot, dtype=float)
    n = len(y)
    for i in range(n_boot):
        index = rng.integers(0, n, n)
        diffs[i] = np.mean(np.abs(y[index] - a[index])) - np.mean(np.abs(y[index] - b[index]))
    return BootstrapResult(
        mean_diff=float(np.mean(np.abs(y - a)) - np.mean(np.abs(y - b))),
        low=float(np.percentile(diffs, 2.5)),
        high=float(np.percentile(diffs, 97.5)),
        n_boot=n_boot,
    )


def decide(
    model_mae: float,
    target_mae: float,
    min_mae: float,
    guardrails_ok: bool,
    latency_ok: bool,
) -> str:
    """三档判定：达标 / 部分达标 / 未达标。"""
    if model_mae > min_mae:
        return "未达标"
    if model_mae <= target_mae and guardrails_ok and latency_ok:
        return "达标"
    return "部分达标"


def evaluate_t1_test(
    test: pd.DataFrame,
    bundle: PriceBundle,
    target_mae: float,
    min_mae: float,
) -> dict[str, object]:
    """test 只评一次：T1 只用已成交行，特征 stats 来自 train。"""
    sold = test[pd.to_numeric(test["sold_price"], errors="coerce").notna()].reset_index(drop=True)
    if sold.empty:
        raise ValueError("test 没有已成交行")
    x_test = build_matrix(sold, "t1", bundle.stats).to_numpy(dtype=float)
    y_test = pd.to_numeric(sold["sold_price"], errors="coerce").to_numpy(dtype=float)
    pred_model = predict_price(bundle.model, x_test)
    pred_base = bundle.baseline.predict(prepare(sold))
    model_metrics = {
        "mae": mae(y_test, pred_model),
        "rmse": rmse(y_test, pred_model),
        "mape": mape(y_test, pred_model),
        "p95_abs_error": p95_abs_error(y_test, pred_model),
    }
    baseline_metrics = {
        "mae": mae(y_test, pred_base),
        "rmse": rmse(y_test, pred_base),
        "mape": mape(y_test, pred_base),
        "p95_abs_error": p95_abs_error(y_test, pred_base),
    }
    diff = float(model_metrics["mae"] - baseline_metrics["mae"])
    relative = diff / baseline_metrics["mae"] if baseline_metrics["mae"] else float("nan")
    boot = paired_bootstrap_mae_diff(y_test, pred_model, pred_base)
    guardrails_ok = (
        model_metrics["rmse"] <= baseline_metrics["rmse"]
        and model_metrics["p95_abs_error"] <= baseline_metrics["p95_abs_error"]
    )
    latency = model_latency(bundle, sold.head(min(len(sold), 200)))
    latency_ok = float(latency["p95_ms"]) < LATENCY_LIMIT_MS
    decision = decide(
        float(model_metrics["mae"]),
        target_mae,
        min_mae,
        guardrails_ok,
        latency_ok,
    )
    eval_frame = sold.assign(
        sold_price_num=y_test,
        pred=pred_model,
        baseline=pred_base,
        abs_err=np.abs(y_test - pred_model),
    )
    eval_frame["band"] = pd.qcut(
        eval_frame["sold_price_num"],
        4,
        labels=["Q1 低价", "Q2 中低", "Q3 中高", "Q4 高价"],
        duplicates="drop",
    )
    slices = []
    for band, group in eval_frame.groupby("band", observed=True):
        model_mae = float(np.mean(np.abs(group["sold_price_num"] - group["pred"])))
        base_mae = float(np.mean(np.abs(group["sold_price_num"] - group["baseline"])))
        slices.append(
            {
                "band": str(band),
                "n": int(len(group)),
                "baseline_mae": base_mae,
                "model_mae": model_mae,
                "diff": model_mae - base_mae,
            }
        )
    bad = eval_frame.sort_values("abs_err", ascending=False).head(5)
    high_band_start = float(eval_frame["sold_price_num"].quantile(0.75))
    badcases = []
    for _, row in bad.iterrows():
        price = parse_price(row["listed_price"])
        if pd.isna(row["model"]):
            field, attribution, next_action = (
                "model",
                "特征：型号缺失",
                "补型号；缺失时标注参考价置信度低",
            )
        elif pd.isna(price) or price <= 0 or price >= 100_000:
            field, attribution, next_action = (
                "listed_price",
                "数据：挂牌价无效",
                "清洗价格；检查价差是否被扭曲",
            )
        elif float(row["sold_price_num"]) >= high_band_start:
            field, attribution, next_action = (
                "sold_price",
                "模型：高价段外推",
                "补高价位样本；检查树的最大叶子/损失",
            )
        elif (
            not pd.isna(row["title"])
            and not pd.isna(row["model"])
            and str(row["model"]) not in str(row["title"])
        ):
            field, attribution, next_action = (
                "title",
                "特征：标题/型号冲突",
                "检查标题与结构化字段的一致性",
            )
        else:
            field, attribution, next_action = (
                "model",
                "模型：普通尾部误差",
                "看同组切片；补样本或特征",
            )
        badcases.append(
            {
                "listing_id": str(row["listing_id"]),
                "category": str(row["category"]),
                "model": "缺失" if pd.isna(row["model"]) else str(row["model"]),
                "condition": str(row["condition"]),
                "sold_price": float(row["sold_price_num"]),
                "pred": float(row["pred"]),
                "abs_err": float(row["abs_err"]),
                "field": field,
                "attribution": attribution,
                "next_action": next_action,
            }
        )
    return {
        "task": "t1",
        "n_test": int(len(test)),
        "n_sold": int(len(sold)),
        "model_version": bundle.meta["model_version"],
        "model": model_metrics,
        "baseline": baseline_metrics,
        "diff": diff,
        "relative": float(relative),
        "bootstrap": {
            "mean_diff": boot.mean_diff,
            "low": boot.low,
            "high": boot.high,
            "n_boot": boot.n_boot,
        },
        "latency": latency,
        "guardrails_ok": bool(guardrails_ok),
        "latency_ok": bool(latency_ok),
        "target_mae": float(target_mae),
        "min_mae": float(min_mae),
        "decision": decision,
        "slices": slices,
        "badcases": badcases,
    }


# 第 35 章 val 读数（冻结的历史记录；本章不重算、不改写）。
T2_VAL_HISTORY: dict[str, float | int] = {
    "n": 736,
    "positives": 31,
    "baseline_recall": 0.258,
    "baseline_precision": 0.216,
    "baseline_fp": 29,
    "baseline_ap": 0.206,
    "best_model_recall": 0.226,
    "best_model": "逻辑回归",
    "forest_recall": 0.129,
    "hist_recall": 0.065,
    "target_recall": 0.358,
}


def write_test_run(payload: dict[str, object], report_dir: Path) -> Path:
    import json

    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / "test_run.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
