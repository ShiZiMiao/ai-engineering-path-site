"""第 35 章命令行入口：特征、对比、消融、误差分析、容量扫描、检查。"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from analysis import (
    paired_bootstrap_mae_diff,
    price_badcases,
    price_frame,
    risk_badcases,
    risk_frame,
    seller_scope,
    slice_price,
    slice_risk,
    slice_seller_scope,
)
from checks import check_data
from compare import (
    ablation_price,
    ablation_risk,
    best_primary_price_model,
    best_primary_risk_model,
    build_price_data,
    build_risk_data,
    capacity_sweep,
    run_price_comparison,
    run_risk_comparison,
    select_price_model,
    select_risk_model,
)
from data import load_data
from features import T1_FEATURES, T2_FEATURES
from models import make_price_models, make_risk_models, predict_price, predict_score

_T1_FORBIDDEN = (
    "listed_price",
    "sold_price",
    "sold_at",
    "risk_label",
    "listing_id",
    "seller_id",
)
_T2_FORBIDDEN = ("sold_price", "sold_at", "risk_label", "listing_id", "seller_id")


def _fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _print_price_table(rows: list[dict[str, object]]) -> None:
    print("model       mae     rmse    p95     mape%   p95_ms  n")
    for row in rows:
        print(
            f"{str(row['model']):<11} "
            f"{_fmt(row['mae']):>7} {_fmt(row['rmse']):>7} "
            f"{_fmt(row['p95']):>7} {_fmt(row['mape']):>7} "
            f"{_fmt(row['p95_ms']):>7} {int(row['n']):>4}"
        )


def _print_risk_table(rows: list[dict[str, object]]) -> None:
    print("model       recall  precision  fp    ap      p95_ms  n")
    for row in rows:
        print(
            f"{str(row['model']):<11} "
            f"{_fmt(row['recall']):>7} {_fmt(row['precision']):>9} "
            f"{int(row['fp']):>4} {_fmt(row['ap']):>7} "
            f"{_fmt(row['p95_ms']):>7} {int(row['n']):>4}"
        )


def _audit_features(names: tuple[str, ...], forbidden: tuple[str, ...]) -> list[str]:
    return [name for name in names if any(token in name for token in forbidden)]


def cmd_features(args: argparse.Namespace) -> None:
    raw, splits = load_data(args.seed)
    price = build_price_data(splits.train, splits.val)
    risk = build_risk_data(splits.train, splits.val)
    print(f"raw: {raw.shape[0]} rows x {raw.shape[1]} cols")
    print(
        f"split: train={len(splits.train)} val={len(splits.val)} "
        f"test={len(splits.test)}（test 封存）"
    )
    print(f"T1 train (sold): {len(price.train_sold)}")
    print(f"T1 val (sold): {len(price.val_sold)}")
    print(f"T1 features: {len(T1_FEATURES)}")
    print(f"T2 train: {len(risk.train)}")
    print(f"T2 val: {len(risk.val)}")
    print(f"T2 features: {len(T2_FEATURES)}")
    nan_t1 = int(np.isnan(price.x_train).sum() + np.isnan(price.x_val).sum())
    nan_t2 = int(np.isnan(risk.x_train).sum() + np.isnan(risk.x_val).sum())
    print(f"nan: T1 {nan_t1} / T2 {nan_t2}")
    for label, names, forbidden in (
        ("t1", T1_FEATURES, _T1_FORBIDDEN),
        ("t2", T2_FEATURES, _T2_FORBIDDEN),
    ):
        bad = _audit_features(names, forbidden)
        print(f"leakage {label}: {'ok' if not bad else bad}")
    missing = {
        "category": int(raw["category"].isna().sum()),
        "model": int(raw["model"].isna().sum()),
        "condition": int(raw["condition"].isna().sum()),
        "usage_months": int(raw["usage_months"].isna().sum()),
        "has_box": int(raw["has_box"].isna().sum()),
        "title": int(raw["title"].isna().sum()),
    }
    print("missing: " + ", ".join(f"{key} {value}" for key, value in missing.items()))


def cmd_compare(args: argparse.Namespace) -> None:
    _raw, splits = load_data(args.seed)
    price_rows, _price = run_price_comparison(splits.train, splits.val)
    risk_rows, _risk = run_risk_comparison(splits.train, splits.val)
    print("T1 参考价（val；test 封存）")
    _print_price_table(price_rows)
    baseline_mae = float(price_rows[0]["mae"])
    print(f"acceptance: mae <= {0.9 * baseline_mae:.3f}（0.9 x baseline）")
    print("T2 风险提示（val；top 5% 复核容量）")
    _print_risk_table(risk_rows)
    baseline_recall = float(risk_rows[0]["recall"])
    print(f"acceptance: recall >= {baseline_recall + 0.10:.3f}（baseline + 0.10）")
    print(f"selection: T1 {select_price_model(price_rows)}; T2 {select_risk_model(risk_rows)}")


def cmd_ablation(args: argparse.Namespace) -> None:
    _raw, splits = load_data(args.seed)
    price_rows, _price = run_price_comparison(splits.train, splits.val)
    risk_rows, _risk = run_risk_comparison(splits.train, splits.val)
    price_model = best_primary_price_model(price_rows)
    risk_model = best_primary_risk_model(risk_rows)
    print(f"T1 ablation（诊断对象 {price_model}；不代表最终选型；val MAE）")
    print("group       n_features   n     mae     delta")
    for row in ablation_price(splits.train, splits.val, price_model):
        print(
            f"{str(row['group']):<11} {int(row['n_features']):>10} "
            f"{int(row['n']):>4} {_fmt(row['mae']):>7} {_fmt(row['delta']):>7}"
        )
    print(f"T2 ablation（诊断对象 {risk_model}；不代表最终选型；val Recall@5%）")
    print("group       n_features   n     recall  delta")
    for row in ablation_risk(splits.train, splits.val, risk_model):
        print(
            f"{str(row['group']):<11} {int(row['n_features']):>10} "
            f"{int(row['n']):>4} {_fmt(row['recall']):>7} {_fmt(row['delta']):>7}"
        )


def _fit_best_price(args: argparse.Namespace):
    _raw, splits = load_data(args.seed)
    price_rows, price = run_price_comparison(splits.train, splits.val)
    name = best_primary_price_model(price_rows)
    model = make_price_models()[name]
    model.fit(price.x_train, price.y_train)
    pred = predict_price(model, price.x_val)
    return splits, price_rows, price, name, model, pred


def _fit_best_risk(args: argparse.Namespace):
    _raw, splits = load_data(args.seed)
    risk_rows, risk = run_risk_comparison(splits.train, splits.val)
    name = best_primary_risk_model(risk_rows)
    model = make_risk_models()[name]
    model.fit(risk.x_train, risk.y_train)
    scores = predict_score(model, risk.x_val)
    return splits, risk_rows, risk, name, model, scores


def cmd_errors(args: argparse.Namespace) -> None:
    _splits, price_rows, price, name, _model, pred = _fit_best_price(args)
    selected_price = select_price_model(price_rows)
    if selected_price == "baseline":
        print(f"T1 无模型过线；以下用 {name} 作诊断对象，不代表最终选型")
    frame = price_frame(price.val_sold, pred)
    for column in ("model_missing", "condition_missing", "usage_missing", "has_box_missing"):
        frame[column] = price.x_val[:, T1_FEATURES.index(column)]
    frame["tenure_bin"] = pd.cut(
        frame["seller_tenure_days"],
        bins=[0, 180, 365, 730, 1_500],
        include_lowest=True,
    )
    print(f"T1 error slices（{name}；val）")
    for by in ("category_clean", "condition_clean", "price_band", "model_missing", "tenure_bin"):
        print(f"\n[{by}]")
        print(slice_price(frame, by).to_string(index=False))
    print(f"\nT1 badcases（top {args.top}）")
    print(price_badcases(frame, n=args.top).to_string(index=False))
    boot = paired_bootstrap_mae_diff(price.y_val, pred, price.baseline_val)
    print(
        "T1 paired bootstrap（model - baseline MAE）："
        f"{boot.mean_diff:.3f} [{boot.low:.3f}, {boot.high:.3f}]"
    )

    _splits2, risk_rows, risk, risk_name, _risk_model, scores = _fit_best_risk(args)
    selected_risk = select_risk_model(risk_rows)
    if selected_risk == "baseline":
        print(f"T2 无模型过线；以下用 {risk_name} 作诊断对象，不代表最终选型")
    rframe = risk_frame(risk.val, scores)
    rframe["gap_missing"] = risk.x_val[:, T2_FEATURES.index("gap_missing")]
    rframe["price_invalid"] = risk.x_val[:, T2_FEATURES.index("price_invalid")]
    rframe["title_model_match"] = risk.x_val[:, T2_FEATURES.index("title_model_match")]
    rframe["seller_scope"] = seller_scope(rframe, set(risk.train["seller_id"]))
    print(f"\nT2 error slices（{risk_name}；val；top 5%）")
    for by in ("category_clean", "seller_scope", "gap_missing"):
        print(f"\n[{by}]")
        print(slice_risk(rframe, by).to_string(index=False))
    print("\nT2 seller seen/unseen（L3 只报告）")
    print(slice_seller_scope(rframe, set(risk.train["seller_id"]), "score").to_string(index=False))
    false_negative, false_positive = risk_badcases(rframe, n=args.top)
    print(f"\nT2 false negatives（top {args.top}）")
    print(false_negative.to_string(index=False))
    print(f"\nT2 false positives（top {args.top}）")
    print(false_positive.to_string(index=False))


def cmd_capacity(args: argparse.Namespace) -> None:
    _splits, risk_rows, risk, name, _model, scores = _fit_best_risk(args)
    selected = select_risk_model(risk_rows)
    label = (
        f"诊断对象 {name}；最终保留 {selected}" if selected == "baseline" else f"选型 {selected}"
    )
    fractions = (0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10)
    print(f"T2 capacity sweep（{label}；val；容量是业务约束，不在本章重选）")
    print("frac   capacity  recall  precision  fp")
    for row in capacity_sweep(scores, risk.y_val, fractions):
        print(
            f"{row['capacity_frac']:.2f} {int(row['capacity']):>9} "
            f"{row['recall']:.3f} {row['precision']:>9.3f} {int(row['fp']):>3}"
        )


def cmd_check(args: argparse.Namespace) -> None:
    if args.seed != 2035:
        raise SystemExit(
            "check 固定 seed=2035（数据不变式硬编码）；其他 seed 请用 features/compare"
        )
    raw, splits = load_data(args.seed)
    info = check_data(raw)
    print("raw-table check（含 test 行；只做完整性断言，不建特征、不评估模型）")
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
    print(f"risk_recall_at_5pct: {info['risk_recall_at_5pct']:.3f}")
    assert info["split_sizes"] == {"train": 3472, "val": 736, "test": 742}
    assert abs(float(info["baseline_mae"]) - 25.918) < 1e-3
    assert abs(float(info["risk_recall_at_5pct"]) - 0.258) < 1e-3
    price = build_price_data(splits.train, splits.val)
    risk = build_risk_data(splits.train, splits.val)
    assert not np.isnan(price.x_train).any() and not np.isnan(price.x_val).any()
    assert not np.isnan(risk.x_train).any() and not np.isnan(risk.x_val).any()
    for label, names, forbidden in (
        ("t1", T1_FEATURES, _T1_FORBIDDEN),
        ("t2", T2_FEATURES, _T2_FORBIDDEN),
    ):
        assert not _audit_features(names, forbidden), f"{label} 特征泄漏"
    linear = make_price_models()["linear"]
    linear.fit(price.x_train, price.y_train)
    assert np.isfinite(predict_price(linear, price.x_val)).all()
    logistic = make_risk_models()["logistic"]
    logistic.fit(risk.x_train, risk.y_train)
    assert np.isfinite(predict_score(logistic, risk.x_val)).all()
    print("check: ok（全表计数含 test 行；test split 只做长度/重叠断言，不建特征、不评估）")


def cmd_figures(args: argparse.Namespace) -> None:
    from make_figures import generate

    paths = generate(args.seed, args.out)
    for path in paths:
        print(str(path))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 35 章 P1 实现：特征、模型与实验")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--seed", type=int, default=2035)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("features", parents=[common], help="打印特征表形状、缺失率与泄漏检查")
    p.set_defaults(func=cmd_features)

    p = sub.add_parser("compare", parents=[common], help="val 上的基线/线性/树对比")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("ablation", parents=[common], help="特征组消融")
    p.set_defaults(func=cmd_ablation)

    p = sub.add_parser("errors", parents=[common], help="切片、badcase 与配对 bootstrap")
    p.add_argument("--top", type=int, default=10)
    p.set_defaults(func=cmd_errors)

    p = sub.add_parser("capacity", parents=[common], help="T2 复核容量敏感性（选做）")
    p.set_defaults(func=cmd_capacity)

    p = sub.add_parser("check", parents=[common], help="数据/切分/特征/模型冒烟")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("figures", parents=[common], help="生成图 35.2 的 light/dark SVG")
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_figures)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
