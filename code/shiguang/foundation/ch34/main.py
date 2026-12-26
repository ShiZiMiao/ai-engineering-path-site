"""第 34 章命令行入口：数据、指标小表、规则基线、检查。"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from baseline import (
    benchmark_latency,
    evaluate_price,
    evaluate_risk,
    fit_price_baseline,
    prepare,
    score_risk,
)
from checks import check_data
from data import generate_raw, load_data, write_csv
from metrics import (
    average_precision,
    f1,
    mae,
    mape,
    p95_abs_error,
    precision,
    recall,
    recall_at_capacity,
    rmse,
)


def _missing_counts(df: pd.DataFrame) -> dict[str, int]:
    cols = ("category", "model", "condition", "usage_months", "has_box", "title")
    return {col: int(df[col].isna().sum()) for col in cols}


def _anomaly_counts(df: pd.DataFrame) -> dict[str, int]:
    price_text = df["listed_price"].map(lambda value: str(value).strip())
    usage = pd.to_numeric(df["usage_months"], errors="coerce")
    return {
        "price_zero": int(price_text.eq("0").sum()),
        "price_999999": int(price_text.eq("999999").sum()),
        "price_text": int(price_text.eq("面议").sum()),
        "price_comma": int(price_text.str.contains(",", regex=False).sum()),
        "usage_neg": int((usage < 0).sum()),
        "usage_240": int((usage == 240).sum()),
    }


def cmd_data(args: argparse.Namespace) -> None:
    raw = generate_raw(args.seed)
    _, splits = load_data(args.seed)
    print(f"shape: {raw.shape}")
    print(f"unique listing_id: {raw['listing_id'].nunique()}")
    print(f"duplicate rows: {len(raw) - raw['listing_id'].nunique()}")
    sold = raw["sold_price"].notna()
    print(f"sold: {int(sold.sum())}/{len(raw)} = {sold.mean():.3f}")
    print(f"risk: {int(raw['risk_label'].sum())}/{len(raw)} = {raw['risk_label'].mean():.3f}")
    print("missing: " + ", ".join(f"{k} {v}" for k, v in _missing_counts(raw).items()))
    print("anomalies: " + ", ".join(f"{k} {v}" for k, v in _anomaly_counts(raw).items()))
    listed = pd.to_datetime(raw["listed_at"], errors="coerce", format="mixed")
    print(f"date range: {listed.min().date()} – {listed.max().date()}")
    print(f"split: train={len(splits.train)} val={len(splits.val)} test={len(splits.test)}")
    print(raw.head(3).to_string(index=False))
    if args.write:
        write_csv(raw, args.write)
        print(f"written: {args.write}")


def cmd_metrics(_args: argparse.Namespace) -> None:
    actual = np.asarray([100, 120, 80, 200, 150, 90, 110, 130], dtype=float)
    predicted = np.asarray([110, 115, 70, 210, 140, 95, 110, 125], dtype=float)
    print("regression demo")
    print(f"mae: {mae(actual, predicted):.3f}")
    print(f"rmse: {rmse(actual, predicted):.3f}")
    print(f"mape: {mape(actual, predicted):.3f}%")
    print(f"p95_abs_error: {p95_abs_error(actual, predicted):.3f}")

    y = np.asarray([1, 1, 0, 0, 1, 0, 0, 0], dtype=int)
    scores = np.asarray([0.90, 0.70, 0.60, 0.40, 0.35, 0.30, 0.20, 0.10])
    pred = (scores >= 0.50).astype(int)
    at_capacity = recall_at_capacity(y, scores, capacity=3)
    print("classification demo（threshold=0.50）")
    print(f"precision: {precision(y, pred):.3f}")
    print(f"recall: {recall(y, pred):.3f}")
    print(f"f1: {f1(y, pred):.3f}")
    print(
        "top-3 capacity: "
        f"tp={at_capacity['tp']} fp={at_capacity['fp']} "
        f"recall={at_capacity['recall']:.3f} "
        f"precision={at_capacity['precision']:.3f}"
    )
    print(f"average_precision: {average_precision(y, scores):.3f}")


def cmd_baseline(args: argparse.Namespace) -> None:
    _raw, splits = load_data(args.seed)
    train = prepare(splits.train)
    val = prepare(splits.val)
    baseline = fit_price_baseline(splits.train)
    predictions = baseline.predict(val)
    price_metrics = evaluate_price(splits.val, predictions)

    naive = float(train["sold_price_num"].median())
    val_sold = val[val["sold_price_num"].notna()]
    naive_mae = mae(
        val_sold["sold_price_num"],
        np.full(len(val_sold), naive, dtype=float),
    )
    print("T1 price baseline（val；test 封存）")
    print(f"n_sold: {price_metrics['n']}")
    print(f"baseline_mae: {price_metrics['mae']:.3f}")
    print(f"baseline_rmse: {price_metrics['rmse']:.3f}")
    print(f"baseline_mape: {price_metrics['mape']:.3f}%")
    print(f"baseline_p95_abs_error: {price_metrics['p95_abs_error']:.3f}")
    print(f"naive_global_median_mae: {naive_mae:.3f}")
    print(f"improvement_vs_naive: {(naive_mae - price_metrics['mae']) / naive_mae:.3f}")

    risk_scores = score_risk(val, baseline)
    risk_metrics = evaluate_risk(splits.val, risk_scores)
    print("T2 risk baseline（val；top 5% 复核容量）")
    print(f"n: {risk_metrics['n']} positives: {risk_metrics['positives']}")
    print(f"base_rate: {risk_metrics['base_rate']:.3f}")
    print(f"capacity: {risk_metrics['capacity']}")
    print(f"tp: {risk_metrics['tp']} fp: {risk_metrics['fp']}")
    print(f"recall_at_capacity: {risk_metrics['recall_at_capacity']:.3f}")
    print(f"precision_at_capacity: {risk_metrics['precision_at_capacity']:.3f}")
    print(f"average_precision: {risk_metrics['average_precision']:.3f}")

    latency = benchmark_latency(val, baseline, n=args.latency_n)
    print("baseline latency（单条、CPU、特征已就绪）")
    print(f"n: {latency['n']} p50_ms: {latency['p50_ms']:.4f} p95_ms: {latency['p95_ms']:.4f}")


def cmd_check(args: argparse.Namespace) -> None:
    raw = generate_raw(args.seed)
    info = check_data(raw)
    print(f"rows: {info['rows']} unique_ids: {info['unique_ids']}")
    print(f"sold: {info['sold_rows']}/{info['rows']} = {info['sold_rate']:.3f}")
    print(f"risk: {info['risk_rows']}/{info['rows']} = {info['risk_rate']:.3f}")
    print(
        "split: "
        f"train={info['split_sizes']['train']} "
        f"val={info['split_sizes']['val']} "
        f"test={info['split_sizes']['test']}"
    )
    print(f"baseline_mae: {info['baseline_mae']:.3f}")
    print(f"naive_mae: {info['naive_mae']:.3f}")
    print(f"risk_recall_at_5pct: {info['risk_recall_at_5pct']:.3f}")
    print(f"risk_base_rate: {info['risk_base_rate']:.3f}")
    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 34 章 P1 立项：定价与风险")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--seed", type=int, default=2035)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("data", parents=[common], help="打印原始表计数、基率与切分")
    p.add_argument("--write", default=None, help="可选写 CSV 路径（默认不落盘）")
    p.set_defaults(func=cmd_data)

    p = sub.add_parser("metrics", help="8 个样本的小表指标手算")
    p.set_defaults(func=cmd_metrics)

    p = sub.add_parser("baseline", parents=[common], help="val 上的定价/风险基线")
    p.add_argument("--latency-n", dest="latency_n", type=int, default=500)
    p.set_defaults(func=cmd_baseline)

    p = sub.add_parser("check", parents=[common], help="数据不变量 + 切分 + 基线冒烟")
    p.set_defaults(func=cmd_check)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
