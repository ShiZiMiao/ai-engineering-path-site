"""第 28 章 CLI：表、质量报告、特征、管线与泄漏诊断。

用法（PowerShell，在 code/shiguang/foundation/ch28 下）：
    python main.py table
    python main.py quality
    python main.py features
    python main.py pipeline
    python main.py leak
    python main.py check
"""

from __future__ import annotations

import argparse

from data import make_listings
from features import apply_features, fit_features
from pipeline import evaluate_split, leak_demo
from quality import clean_for_modeling, quality_report, split_report, time_split


def cmd_table() -> None:
    df = make_listings()
    print(df.head(8).to_string(index=False))
    print("---")
    print(df.dtypes.to_string())


def cmd_quality() -> None:
    raw = make_listings()
    print("=== 原始表 ===")
    for key, value in quality_report(raw).items():
        print(f"{key}: {value}")

    cleaned, clean_report = clean_for_modeling(raw)
    print("=== 清洗后 ===")
    for key, value in clean_report.items():
        print(f"{key}: {value}")

    train, val, test = time_split(cleaned)
    print("=== 时间切分 ===")
    for key, value in split_report(train, val, test).items():
        print(f"{key}: {value}")


def cmd_features() -> None:
    raw = make_listings()
    cleaned, _ = clean_for_modeling(raw)
    train, val, test = time_split(cleaned)
    train_fit = train.loc[~train["is_anomaly"]]
    val_eval = val.loc[~val["is_anomaly"]]
    test_eval = test.loc[~test["is_anomaly"]]
    params = fit_features(train_fit)

    for name, split in (("train", train_fit), ("val", val_eval), ("test", test_eval)):
        X = apply_features(split, params)
        print(f"{name}: rows={len(X)} cols={X.shape[1]} missing={int(X.isna().sum().sum())}")
    print("columns:", ", ".join(apply_features(train_fit, params).columns))


def cmd_pipeline() -> None:
    raw = make_listings()
    cleaned, _ = clean_for_modeling(raw)
    train, val, _ = time_split(cleaned)
    result = evaluate_split(train, val)
    print(f"n_features: {result['n_features']}")
    print(
        f"n_train_fit: {result['n_train_fit']} "
        f"(excluded_anomaly={result['excluded_anomaly_train']})"
    )
    print(f"n_val_eval: {result['n_val_eval']} (excluded_anomaly={result['excluded_anomaly_val']})")
    print(f"train_mse: {result['train_mse']:.2f}")
    print(f"val_mse: {result['val_mse']:.2f}")
    print("解释：train_mse 是训练集拟合误差；val_mse 是验证集误差；异常行已排除并计数。")
    print("MSE 的差不是业务好坏；指标、CV、阈值在第 29 章。")


def cmd_leak() -> None:
    raw = make_listings()
    cleaned, _ = clean_for_modeling(raw)
    for key, value in leak_demo(cleaned).items():
        if isinstance(value, float):
            print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: {value}")
    print("说明：preprocessing_* 只用 usage_months 做插补对比；min-max 仿射对带截距 lstsq 不敏感，")
    print("所以看插补中位数差异与 usage-only MSE，而不是指望全特征 MSE 一定大幅变化。")


def cmd_check() -> None:
    raw = make_listings()
    assert len(raw) == 240, "行数应为 240"
    assert len(raw.columns) == 9, "字段应为 9 个"
    cleaned, clean_report = clean_for_modeling(raw)
    assert clean_report["excluded_label_missing_rows"] == 0
    assert clean_report["unmapped_switch_type"] == 0
    assert not cleaned[["condition_unmapped", "has_box_unmapped"]].any().any()
    assert not cleaned["switch_type_unmapped"].any()
    train, val, test = time_split(cleaned)
    assert len(train) + len(val) + len(test) == len(cleaned)
    assert set(train.index).isdisjoint(val.index)
    assert set(train.index).isdisjoint(test.index)
    assert set(val.index).isdisjoint(test.index)
    assert train["listed_at_parsed"].max() <= val["listed_at_parsed"].min()
    assert val["listed_at_parsed"].max() <= test["listed_at_parsed"].min()

    train_fit = train.loc[~train["is_anomaly"]]
    params = fit_features(train_fit)
    X = apply_features(train_fit, params)
    assert X.isna().sum().sum() == 0
    assert "listing_id" not in X.columns
    assert "sold_price" not in X.columns
    assert "needs_review" not in X.columns
    assert "is_anomaly" not in X.columns
    print("check ok：行数/字段/标签缺失/键归一/未映射/切分/特征形状/无 ID/无标签通过。")


def main() -> None:
    parser = argparse.ArgumentParser(description="第 28 章数据、特征与管线")
    parser.add_argument(
        "command",
        choices=("table", "quality", "features", "pipeline", "leak", "check"),
    )
    args = parser.parse_args()
    commands = {
        "table": cmd_table,
        "quality": cmd_quality,
        "features": cmd_features,
        "pipeline": cmd_pipeline,
        "leak": cmd_leak,
        "check": cmd_check,
    }
    commands[args.command]()


if __name__ == "__main__":
    main()
