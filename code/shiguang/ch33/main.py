"""第 33 章命令行入口：数据、分组审计、阈值扫描、代理变量、检查。"""

from __future__ import annotations

import argparse

from audit import fit_scores, proxy_compare, threshold_sweep
from checks import check_data
from data import FEATURE_COLUMNS, LABEL, load_data
from metrics import compute_metrics, format_report, group_report


def cmd_data(args: argparse.Namespace) -> None:
    df, splits = load_data(args.seed, args.split_seed)
    print(f"shape: {df.shape}")
    counts = df["seller_group"].value_counts()
    print("groups: " + ", ".join(f"{g} {int(counts[g])}" for g in ("甲", "乙")))
    for group in ("甲", "乙"):
        sub = df[df["seller_group"].eq(group)]
        print(f"base_rate[{group}]: {sub[LABEL].sum()}/{len(sub)} = {sub[LABEL].mean():.3f}")
    print(f"split: train={len(splits.train)} val={len(splits.val)} test={len(splits.test)}")
    print(df[list(FEATURE_COLUMNS)].describe().round(2).to_string())
    print()
    print(df.head(3).to_string(index=False))


def _overall_line(metrics: dict[str, float | int]) -> str:
    return (
        f"n={metrics['n']} sel={metrics['selection_rate']:.3f} "
        f"tpr={metrics['tpr']:.3f} fpr={metrics['fpr']:.3f} "
        f"ppv={metrics['ppv']:.3f} acc={metrics['accuracy']:.3f}"
    )


def cmd_fairness(args: argparse.Namespace) -> None:
    _df, splits = load_data(args.seed, args.split_seed)
    _, scores = fit_scores(splits.train, splits.test)
    pred = (scores >= args.threshold).astype(int)
    print(f"threshold: {args.threshold:.2f}")
    print("overall: " + _overall_line(compute_metrics(splits.test[LABEL], pred)))
    raw = group_report(splits.test, pred)
    print(format_report(raw).to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    print("counts:")
    print(raw[["group", "tp", "fp", "tn", "fn"]].to_string(index=False))
    print("提示：整体准确率不低，不等于两组错误率相同；看 tpr/fpr 与区间。")


def cmd_threshold(args: argparse.Namespace) -> None:
    _df, splits = load_data(args.seed, args.split_seed)
    _, scores = fit_scores(splits.train, splits.val)
    table = threshold_sweep(splits.val, scores)
    cols = ["threshold", "group", "selection_rate", "tpr", "fpr", "ppv", "accuracy"]
    print("split: val（阈值只在这里选；test 不参与调参）")
    print(table[cols].to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    print("提示：阈值一换，选择率/TPR/FPR 都会变；先问业务能接受哪种错误。")


def cmd_proxy(args: argparse.Namespace) -> None:
    _df, splits = load_data(args.seed, args.split_seed)
    table = proxy_compare(splits.train, splits.test)
    cols = ["version", "group", "selection_rate", "tpr", "fpr", "ppv", "accuracy"]
    print(table[cols].to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    print("提示：含 seller_group 只作审计对照；去分组后 tenure 仍可能带回差异。")


def cmd_check(args: argparse.Namespace) -> None:
    df, _splits = load_data(args.seed, args.split_seed)
    info = check_data(df, split_seed=args.split_seed, threshold=args.threshold)
    sizes = info["group_sizes"]
    rates = info["base_rates"]
    print(f"groups: 甲 {sizes['甲']}, 乙 {sizes['乙']}")
    print(f"base_rates: 甲 {rates['甲']:.3f}, 乙 {rates['乙']:.3f}")
    print(f"tenure_median_gap: {info['tenure_median_gap']:.1f}")
    print(f"model_metric_gap: {info['model_metric_gap']:.3f}")
    print(f"test_n: {info['test_n']}")
    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 33 章 AI 伦理、隐私与安全基础")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--seed", type=int, default=2033)
    common.add_argument("--split-seed", dest="split_seed", type=int, default=2034)
    sub = parser.add_subparsers(dest="command", required=True)

    for name, func, help_text in (
        ("data", cmd_data, "打印数据口径、基率与切分"),
        ("check", cmd_check, "数据不变量 + 固定 test 上的模型指标"),
    ):
        p = sub.add_parser(name, parents=[common], help=help_text)
        if name == "check":
            p.add_argument("--threshold", type=float, default=0.5)
        p.set_defaults(func=func)

    p = sub.add_parser("fairness", parents=[common], help="固定阈值下的整体/分组指标")
    p.add_argument("--threshold", type=float, default=0.5)
    p.set_defaults(func=cmd_fairness)

    p = sub.add_parser("threshold", parents=[common], help="阈值 0.3–0.7 扫描")
    p.set_defaults(func=cmd_threshold)

    p = sub.add_parser("proxy", parents=[common], help="含分组 vs 去分组留代理")
    p.set_defaults(func=cmd_proxy)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
