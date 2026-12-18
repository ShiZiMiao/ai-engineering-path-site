"""第 29 章命令行入口：指标、曲线、CV、阈值与评估报告。"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from baseline import (
    mean_baseline,
    price_baseline,
    rule_score,
    threshold_by_accuracy,
    threshold_by_cost,
)
from cv import cross_validate, kfold_indices, stratified_kfold_indices, time_series_splits
from data import demo_regression, demo_table, make_dataset
from metrics import (
    accuracy,
    average_precision,
    brier_score,
    confusion_counts,
    f1,
    mae,
    mape,
    mse,
    precision,
    r2,
    recall,
    reliability_curve,
    rmse,
    roc_auc_score,
    roc_curve,
)
from report import build_report, write_report

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "exports/eval_report.md"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """按日期排序后切 60/20/20；返回 df/train/val/test。"""
    df = make_dataset().sort_values("listed_at").reset_index(drop=True)
    n = len(df)
    n_train = int(round(n * 0.6))
    n_val = int(round(n * 0.2))
    train = df.iloc[:n_train].copy()
    val = df.iloc[n_train : n_train + n_val].copy()
    test = df.iloc[n_train + n_val :].copy()
    return df, train, val, test


def _arrays(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    y_cls = df["is_deep_discount"].to_numpy(dtype=int)
    y_reg = df["sold_price"].to_numpy(dtype=float)
    score = rule_score(df)
    pred_price = price_baseline(df)
    return y_cls, y_reg, score, pred_price


def _classification_row(name: str, threshold: float, y: np.ndarray, score: np.ndarray) -> tuple:
    pred = (score >= threshold).astype(int)
    return (
        name,
        threshold,
        accuracy(y, pred),
        precision(y, pred),
        recall(y, pred),
        f1(y, pred),
    )


def _regression_row(
    name: str, y: np.ndarray, pred: np.ndarray
) -> tuple[str, float, float, float, float, float]:
    return (name, mae(y, pred), mse(y, pred), rmse(y, pred), r2(y, pred), mape(y, pred))


def cmd_stats() -> None:
    df, _, _, _ = load_data()
    pos = int(df["is_deep_discount"].sum())
    print(f"rows: {len(df)}")
    print(f"unique_ids: {df['listing_id'].nunique()}")
    print(f"id_range: {df['listing_id'].min()} .. {df['listing_id'].max()}")
    print(f"date_range: {df['listed_at'].min()} .. {df['listed_at'].max()}")
    print(f"positive: {pos} ({pos / len(df):.1%})")
    print("columns: " + ", ".join(df.columns))


def cmd_confusion() -> None:
    _, _, val, _ = load_data()
    y, _, score, _ = _arrays(val)
    threshold = 0.0
    pred = (score >= threshold).astype(int)
    c = confusion_counts(y, pred)
    print(f"threshold: {threshold:.3f}")
    print(f"TP={c['tp']} FP={c['fp']} FN={c['fn']} TN={c['tn']}")
    print(f"accuracy={accuracy(y, pred):.3f}")
    print(f"precision={precision(y, pred):.3f}")
    print(f"recall={recall(y, pred):.3f}")
    print(f"f1={f1(y, pred):.3f}")


def cmd_classification() -> None:
    _, _, val, _ = load_data()
    y, _, score, _ = _arrays(val)
    thresholds = np.unique(np.quantile(score, [0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0]))
    print("threshold  accuracy  precision  recall  f1")
    for threshold in thresholds:
        pred = (score >= threshold).astype(int)
        print(
            f"{threshold:9.3f}  {accuracy(y, pred):8.3f}  {precision(y, pred):9.3f}"
            f"  {recall(y, pred):6.3f}  {f1(y, pred):.3f}"
        )


def cmd_roc() -> None:
    _, _, val, _ = load_data()
    y, _, score, _ = _arrays(val)
    fpr, tpr, _ = roc_curve(y, score)
    print(f"roc_points: {len(fpr)}")
    print(f"roc_auc: {roc_auc_score(y, score):.3f}")
    print(f"average_precision: {average_precision(y, score):.3f}")


def cmd_regression() -> None:
    _, train, val, _ = load_data()
    _, y_reg, _, pred_price = _arrays(val)
    _, y_train, _, _ = _arrays(train)
    mean_pred = mean_baseline(y_train, len(val))
    print("baseline                 MAE     MSE    RMSE      R2    MAPE")
    for name, pred in (("rule 0.85*listed_price", pred_price), ("mean baseline", mean_pred)):
        print(
            f"{name:24s} {mae(y_reg, pred):6.2f} {mse(y_reg, pred):7.1f}"
            f" {rmse(y_reg, pred):7.2f} {r2(y_reg, pred):7.3f}"
            f" {mape(y_reg, pred):7.2f}"
        )


def _cv_results(
    train: pd.DataFrame,
) -> tuple[
    dict[str, dict[str, object]],
    dict[str, dict[str, object]],
]:
    y_cls, y_reg, score, pred_price = _arrays(train)
    splits_reg = kfold_indices(len(train), k=5, seed=42)
    splits_cls = stratified_kfold_indices(y_cls, k=5, seed=42)
    random_results = {
        "RMSE（规则基线）": cross_validate(y_reg, pred_price, rmse, splits_reg),
        "F1（阈值 0）": cross_validate(y_cls, (score >= 0).astype(int), f1, splits_cls),
        "ROC-AUC（规则分数）": cross_validate(y_cls, score, roc_auc_score, splits_cls),
    }
    ts_splits = time_series_splits(train["listed_at"], n_splits=5)
    time_results = {
        "RMSE（规则基线）": cross_validate(y_reg, pred_price, rmse, ts_splits),
        "F1（阈值 0）": cross_validate(y_cls, (score >= 0).astype(int), f1, ts_splits),
        "ROC-AUC（规则分数）": cross_validate(y_cls, score, roc_auc_score, ts_splits),
    }
    return random_results, time_results


def _print_cv(title: str, results: dict[str, dict[str, object]]) -> None:
    print(f"\n{title}")
    print("metric                   mean     std   folds")
    for name, result in results.items():
        values = ", ".join(f"{v:.3f}" for v in result["values"])
        print(f"{name:20s} {result['mean']:7.3f} {result['std']:6.3f}   [{values}]")


def cmd_cv() -> None:
    _, train, _, _ = load_data()
    random_results, time_results = _cv_results(train)
    _print_cv("random / stratified 5-fold (train only)", random_results)
    _print_cv("time-series 5-split (train only)", time_results)


def cmd_threshold() -> None:
    _, _, val, _ = load_data()
    y, _, score, _ = _arrays(val)
    best = threshold_by_cost(y, score, cost_fn=10.0, cost_fp=1.0)
    acc_best = threshold_by_accuracy(y, score)
    print("cost assumption: FN=10, FP=1 (teaching assumption)")
    print(f"cost-optimal threshold: {best['threshold']:.3f}")
    print(f"expected cost: {best['cost']:.3f}")
    print(f"TP={best['tp']} FP={best['fp']} FN={best['fn']} TN={best['tn']}")
    print(f"accuracy-optimal threshold: {acc_best['threshold']:.3f}")
    print(f"accuracy at accuracy-optimal: {acc_best['accuracy']:.3f}")


def cmd_calibration() -> None:
    _, _, val, _ = load_data()
    y, _, score, _ = _arrays(val)
    center = float(np.median(score))
    scale = float(np.std(score)) or 1.0
    probs = 1.0 / (1.0 + np.exp(-(score - center) / scale))
    print("构造伪概率：sigmoid((score - median) / std)；不是平台概率")
    print(f"brier_score: {brier_score(y, probs):.3f}")
    print("mean_pred  observed  n")
    for mean_pred, observed, count in reliability_curve(y, probs, n_bins=5):
        print(f"{mean_pred:9.3f} {observed:9.3f} {count:3d}")
    print(
        "可靠性图：运行 python make_figures.py --full，输出 exports/ch29/fig-29-5-calibration-*.svg"
    )


def cmd_report() -> None:
    df, train, val, test = load_data()
    y_cls_val, y_reg_val, score_val, pred_val = _arrays(val)
    y_cls_test, y_reg_test, score_test, pred_test = _arrays(test)
    _, y_reg_train, _, _ = _arrays(train)

    best = threshold_by_cost(y_cls_val, score_val, cost_fn=10.0, cost_fp=1.0)
    threshold = float(best["threshold"])
    val_rows = [
        _classification_row("阈值 0", 0.0, y_cls_val, score_val),
        _classification_row("代价最优", threshold, y_cls_val, score_val),
        _classification_row("test（只报一次）", threshold, y_cls_test, score_test),
    ]
    regression_rows = [
        _regression_row("规则 0.85×挂牌价", y_reg_val, pred_val),
        _regression_row("均值基线", y_reg_val, mean_baseline(y_reg_train, len(val))),
    ]
    test_rows = [
        _regression_row("规则 0.85×挂牌价", y_reg_test, pred_test),
        _regression_row("均值基线", y_reg_test, mean_baseline(y_reg_train, len(test))),
    ]
    random_results, _ = _cv_results(train)
    cv_rows = [
        (name, float(result["mean"]), float(result["std"]))
        for name, result in random_results.items()
    ]
    text = build_report(
        n_rows=len(df),
        positive_rate=float(df["is_deep_discount"].mean()),
        split_sizes={"train": len(train), "val": len(val), "test": len(test)},
        seed=2029,
        time_window="2024-01-01–2025-06-30",
        positive_label="sold_price / listed_price < 0.80",
        roc_auc=roc_auc_score(y_cls_val, score_val),
        average_precision=average_precision(y_cls_val, score_val),
        regression_rows=regression_rows,
        classification_rows=val_rows,
        cv_rows=cv_rows,
        threshold=threshold,
        cost=float(best["cost"]),
        confusion={
            "tp": int(best["tp"]),
            "fp": int(best["fp"]),
            "fn": int(best["fn"]),
            "tn": int(best["tn"]),
        },
        test_rows=test_rows,
    )
    if REPORT_PATH.exists():
        print(f"warning: {REPORT_PATH} 已存在；测试集只应报一次，确认不是反复调参。")
    out = write_report(REPORT_PATH, text)
    print(f"report: {out}")
    print("test 只在本报告报一次；阈值在验证集上选择。")
    print("报告不自动生成图；交付前先运行 python make_figures.py --full。")


def cmd_check() -> None:
    demo = demo_table()
    y_demo = demo["y"].to_numpy(dtype=int)
    pred_demo = (demo["score"].to_numpy() >= 0.5).astype(int)
    assert confusion_counts(y_demo, pred_demo) == {"tp": 2, "fp": 1, "tn": 4, "fn": 1}
    assert abs(accuracy(y_demo, pred_demo) - 0.75) < 1e-12
    assert abs(precision(y_demo, pred_demo) - 2 / 3) < 1e-12
    assert abs(recall(y_demo, pred_demo) - 2 / 3) < 1e-12
    assert abs(f1(y_demo, pred_demo) - 2 / 3) < 1e-12
    assert abs(roc_auc_score(y_demo, demo["score"]) - 14 / 15) < 1e-12
    assert abs(average_precision(y_demo, demo["score"]) - 11 / 12) < 1e-12

    y_reg, pred_reg = demo_regression()
    assert abs(mae(y_reg, pred_reg) - 17.5) < 1e-12
    assert abs(mse(y_reg, pred_reg) - 375.0) < 1e-12
    assert abs(r2(y_reg, pred_reg) - 0.97) < 1e-12
    assert abs(mape(y_reg, pred_reg) - 7.5) < 1e-12

    df, train, val, test = load_data()
    assert len(df) == 360
    assert df["listing_id"].nunique() == 360
    assert df["listing_id"].min() == "E0001"
    assert df["listing_id"].max() == "E0360"
    assert not df.isna().any().any()
    assert set(df["is_deep_discount"].unique()) <= {0, 1}
    rate = float(df["is_deep_discount"].mean())
    assert 0.05 <= rate <= 0.50
    if not 0.10 <= rate <= 0.35:
        print(f"warning: positive rate {rate:.1%} outside 10–35%；按正文一次性调 0.78/0.82 并记录")
    assert (len(train), len(val), len(test)) == (216, 72, 72)

    splits = kfold_indices(len(train), k=5, seed=42)
    assert len(splits) == 5
    for train_idx, val_idx in splits:
        assert len(np.intersect1d(train_idx, val_idx)) == 0
        assert len(np.union1d(train_idx, val_idx)) == len(train)
    ts_splits = time_series_splits(train["listed_at"], n_splits=5)
    for train_idx, val_idx in ts_splits:
        train_dates = pd.to_datetime(train["listed_at"].iloc[train_idx])
        val_dates = pd.to_datetime(train["listed_at"].iloc[val_idx])
        assert train_dates.max() <= val_dates.min()

    print("check: ok")


COMMANDS = {
    "stats": cmd_stats,
    "confusion": cmd_confusion,
    "classification": cmd_classification,
    "roc": cmd_roc,
    "regression": cmd_regression,
    "cv": cmd_cv,
    "threshold": cmd_threshold,
    "calibration": cmd_calibration,
    "report": cmd_report,
    "check": cmd_check,
}


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in {"-h", "--help"}:
        print("用法: python main.py {" + "|".join(COMMANDS) + "}")
        return
    cmd = args[0]
    if cmd not in COMMANDS:
        raise SystemExit(f"未知命令: {cmd}")
    COMMANDS[cmd]()


if __name__ == "__main__":
    main()
