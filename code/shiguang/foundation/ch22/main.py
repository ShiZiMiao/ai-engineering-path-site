"""第 22 章参考实现 CLI：summary / charts / report / check。"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from charts import create_all_charts
from load import assert_expected_counts, load_dataset
from stats import amount_lines, category_summary, pair_count, pearson_r, summary_stats

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"

logger = logging.getLogger(__name__)


def _print_summary(lines, report: dict[str, object]) -> None:
    amounts = amount_lines(lines)["amount"]
    stats = summary_stats(amounts)
    print(f"raw_rows = {report['raw_rows']}")
    print(f"clean_rows = {report['clean_rows']}")
    print(f"duplicate_rows = {report['duplicate_rows']}")
    print(f"orders = {report['orders']}")
    print(f"products = {report['products']}")
    print(f"amount_lines = {report['amount_lines']}")
    print(f"missing_amount_rows = {report['missing_amount_rows']}")
    print(f"unmatched_rows = {report['unmatched_rows']}")
    print(f"unknown_status = {report['unknown_status']}")
    print(f"gmv = {report['gmv']:.1f}")
    print(f"mean = {stats['mean']:.2f}")
    print(f"median = {stats['median']:.1f}")
    print(f"q1 = {stats['q1']:.1f}")
    print(f"q3 = {stats['q3']:.1f}")
    print(f"iqr = {stats['iqr']:.1f}")
    print(f"upper_fence = {stats['upper_fence']:.2f}")
    print(f"outlier_rows = {int((amounts > stats['upper_fence']).sum())}")
    print(f"pearson_r = {pearson_r(lines):.3f}")


def _print_category(lines) -> None:
    summary = category_summary(lines)
    print("category  gmv     share  lines* orders*")
    print("* lines/orders 含所有状态（56 行）；gmv/share 用 39 行已完成金额。")
    for category, row in summary.iterrows():
        print(
            f"{category:<8}  {row['gmv']:<7.1f} {row['share']:<6.3f} "
            f"{int(row['lines']):<6} {int(row['orders'])}"
        )


def _report_text(lines, report: dict[str, object], theme: str) -> str:
    amounts = amount_lines(lines)["amount"]
    stats = summary_stats(amounts)
    summary = category_summary(lines)
    top = summary.index[0]
    top_gmv = float(summary.loc[top, "gmv"])
    top_share = float(summary.loc[top, "share"])
    r = pearson_r(lines)
    pairs = pair_count(lines)
    outlier_count = int((amounts > stats["upper_fence"]).sum())
    return f"""# 订单金额 EDA 报告（教学样本）

## 1. 问题与范围

- 数据：第 20/21 章同一份合成订单样本；60 行原始明细，去重后 56 行，44 个订单。
- 金额完整：{stats["n"]} 行（已完成 44 行 − 5 行金额缺失）；5 行缺失不填 0。
- 未匹配：2 行 `SP099`（150 元），保留并标“未匹配”，不删。
- 时间：样本没有 `created_at`；本报告不做时间趋势。

## 2. 五张图

![金额分布](fig-22-2-amount-hist-{theme}.png)

![分品类箱线图](fig-22-3-amount-box-{theme}.png)

![单价与数量散点](fig-22-4-price-quantity-{theme}.png)

![排序金额与 IQR 上界](fig-22-5-sorted-amount-{theme}.png)

![品类成交额](fig-22-6-category-gmv-{theme}.png)

## 3. 发现

1. 金额右偏：中位数 {stats["median"]:.1f} 元，均值 {stats["mean"]:.2f} 元；\
{outlier_count} 条 840 元明细把均值拉高。
2. {top} 的 GMV 最高：{top_gmv:,.0f} 元，占 {top_share:.1%}；其中 4 条 840 元批量明细贡献 3360 元。
3. 数量与单价的样本内 Pearson r≈{r:.2f}（n={pairs}）；\
这个正相关主要来自 `SP003` 的 2 件 × 420 元，不能解释为“买得多单价就高”。
4. 4 条 840 元是 IQR 标出的统计离群点，但它们是有效批量订单，不是错误；\
`SP099` 未匹配和 5 行金额缺失是另一类数据质量异常。
5. 数据质量：原始 60 行中 4 行重复已去重，当前 56/39 行不含它们；\
`SP099` 2 行未匹配（150 元）、5 行金额缺失、2 行未知状态；金额图用 n=39，未静默删除。

## 4. 边界与下一步

- 合成教学样本，不是平台真实订单/规模；{stats["n"]} 行是金额完整子集，不是总体。
- 描述性 EDA：不报 p 值、不写“显著”、不做因果推断。
- 下一步：核对 `SP099` 商品主数据；补 5 行金额；按品类/商品分层再看；把结论交给阶段项目 0.5 / P1。
"""


def _run_report(lines, report: dict[str, object], theme: str) -> Path:
    paths = create_all_charts(lines, EXPORTS, theme)
    report_path = EXPORTS / "report.md"
    report_path.write_text(_report_text(lines, report, theme), encoding="utf-8")
    logger.info("wrote %s charts and %s", len(paths), report_path)
    return report_path


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="第 22 章可视化与 EDA 参考实现")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("summary", help="打印计数与汇总统计")
    charts_parser = sub.add_parser("charts", help="生成 5 张图到 exports/")
    charts_parser.add_argument("--theme", choices=["light", "dark"], default="light")
    report_parser = sub.add_parser("report", help="生成 5 张图与 exports/report.md")
    report_parser.add_argument("--theme", choices=["light", "dark"], default="light")
    sub.add_parser("check", help="校验冻结计数")
    args = parser.parse_args()

    lines, report = load_dataset()
    if args.command == "summary":
        _print_summary(lines, report)
        print()
        _print_category(lines)
    elif args.command == "charts":
        paths = create_all_charts(lines, EXPORTS, args.theme)
        print("\n".join(str(path) for path in paths))
    elif args.command == "report":
        print(_run_report(lines, report, args.theme))
    elif args.command == "check":
        assert_expected_counts(report)
        print("counts ok")


if __name__ == "__main__":
    main()
