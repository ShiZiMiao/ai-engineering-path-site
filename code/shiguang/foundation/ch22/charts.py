"""第 22 章的 5 张数据图；统一 light/dark 两套配色。"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from load import load_dataset
from stats import amount_lines, category_summary, pair_count, pearson_r, summary_stats

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

THEMES = {
    "light": {
        "fig": "#f8fafc",
        "ax": "#f8fafc",
        "text": "#334155",
        "grid": "#dce4ef",
        "spine": "#94a3b8",
        "accent": "#0072b2",
        "warn": "#d55e00",
        "muted": "#6b7280",
    },
    "dark": {
        "fig": "#171e2b",
        "ax": "#171e2b",
        "text": "#d0d9e6",
        "grid": "#344258",
        "spine": "#8798b2",
        "accent": "#56b4e9",
        "warn": "#e69f00",
        "muted": "#94a3b8",
    },
}

CATEGORY_COLORS = {
    "数码": "#0072b2",
    "家具": "#e69f00",
    "生活用品": "#009e73",
    "图书": "#cc79a7",
    "未匹配": "#9ca3af",
}
CATEGORY_ORDER = ["数码", "家具", "生活用品", "图书"]


def configure_fonts() -> None:
    """让中文标题/轴标签尽量用系统 CJK 字体；找不到时只警告。"""
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "PingFang SC",
        "Arial Unicode MS",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def apply_theme(fig: Figure, ax: Axes, theme: str) -> None:
    """把背景、文字、网格和边框统一到 light/dark 主题。"""
    colors = THEMES[theme]
    fig.patch.set_facecolor(colors["fig"])
    ax.set_facecolor(colors["ax"])
    ax.tick_params(colors=colors["text"])
    ax.xaxis.label.set_color(colors["text"])
    ax.yaxis.label.set_color(colors["text"])
    ax.title.set_color(colors["text"])
    for spine in ax.spines.values():
        spine.set_color(colors["spine"])
    ax.grid(True, axis="y", color=colors["grid"], linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)


def _legend(ax: Axes, theme: str, **kwargs: object) -> None:
    colors = THEMES[theme]
    legend = ax.legend(frameon=False, **kwargs)
    for text in legend.get_texts():
        text.set_color(colors["text"])
    if legend.get_title() is not None:
        legend.get_title().set_color(colors["text"])


def plot_amount_histogram(ax: Axes, lines: pd.DataFrame, theme: str = "light") -> None:
    """金额直方图：看右偏、尾部与均值/中位数的位置。"""
    colors = THEMES[theme]
    amounts = amount_lines(lines)["amount"]
    stats = summary_stats(amounts)
    bins = list(range(0, 901, 100))
    ax.hist(amounts, bins=bins, color=colors["accent"], edgecolor=colors["fig"], alpha=0.85)
    ax.axvline(
        stats["mean"],
        color=colors["warn"],
        linestyle="--",
        linewidth=1.4,
        label=f"均值 {stats['mean']:.1f}",
    )
    ax.axvline(
        stats["median"],
        color=colors["text"],
        linestyle="-",
        linewidth=1.4,
        label=f"中位数 {stats['median']:.1f}",
    )
    ax.set_xlabel("金额（元）")
    ax.set_ylabel("明细行数")
    ax.set_title(f"已完成明细的金额分布（n={stats['n']}）")
    _legend(ax, theme, loc="upper right")


def plot_amount_box_by_category(ax: Axes, lines: pd.DataFrame, theme: str = "light") -> None:
    """箱线图：4 个业务品类的金额离散与离群点；未匹配 2 行单列。"""
    colors = THEMES[theme]
    completed = amount_lines(lines)
    data = [
        completed.loc[completed["category"].eq(category), "amount"].to_numpy()
        for category in CATEGORY_ORDER
    ]
    box = ax.boxplot(
        data,
        patch_artist=True,
        widths=0.55,
        medianprops={"color": colors["text"], "linewidth": 1.4},
        whiskerprops={"color": colors["spine"], "linewidth": 1.0},
        capprops={"color": colors["spine"], "linewidth": 1.0},
        flierprops={
            "marker": "o",
            "markerfacecolor": colors["warn"],
            "markeredgecolor": colors["warn"],
            "markersize": 5,
            "alpha": 0.9,
        },
    )
    for patch, category in zip(box["boxes"], CATEGORY_ORDER, strict=True):
        patch.set_facecolor(CATEGORY_COLORS[category])
        patch.set_alpha(0.75)
        patch.set_edgecolor(colors["spine"])
    labels = [
        f"{category}\nn={len(values)}"
        for category, values in zip(CATEGORY_ORDER, data, strict=True)
    ]
    ax.set_xticks(range(1, len(labels) + 1))
    ax.set_xticklabels(labels)
    ax.set_ylabel("金额（元）")
    ax.set_title(f"各业务品类金额分布（n={sum(len(values) for values in data)}）")
    ax.grid(True, axis="y", color=colors["grid"], linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)


def plot_price_quantity_scatter(ax: Axes, lines: pd.DataFrame, theme: str = "light") -> None:
    """散点图：数量与单价的表面相关；用固定 seed 的轻微抖动画开重叠点。"""
    colors = THEMES[theme]
    pairs = amount_lines(lines).copy()
    rng = np.random.default_rng(42)
    jitter_q = rng.normal(0.0, 0.03, len(pairs))
    jitter_p = rng.normal(0.0, 2.0, len(pairs))
    quantity = pairs["quantity"].to_numpy(dtype=float) + jitter_q
    price = pairs["unit_price"].to_numpy(dtype=float) + jitter_p
    for category in [*CATEGORY_ORDER, "未匹配"]:
        mask = pairs["category"].eq(category).to_numpy()
        if not mask.any():
            continue
        ax.scatter(
            quantity[mask],
            price[mask],
            s=52,
            color=CATEGORY_COLORS[category],
            edgecolors=colors["fig"],
            linewidths=0.6,
            alpha=0.85,
            label=category,
        )
    r = pearson_r(lines)
    ax.annotate(
        "SP003 批量：2 件 × 420 元\n（4 条 840 元明细）",
        xy=(2.0, 420.0),
        xytext=(1.32, 350.0),
        color=colors["text"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": colors["spine"], "linewidth": 1.0},
    )
    ax.set_xlim(0.8, 2.3)
    ax.set_xlabel("数量（轻微抖动）")
    ax.set_ylabel("单价（元，轻微抖动）")
    ax.set_title(f"单价与数量：样本内 r≈{r:.2f}（n={pair_count(lines)}）")
    _legend(ax, theme, title="品类", loc="upper left", fontsize=8, title_fontsize=8)


def plot_category_gmv(ax: Axes, lines: pd.DataFrame, theme: str = "light") -> None:
    """条形图：品类成交额与占比；未匹配是数据质量标签，不是业务品类。"""
    colors = THEMES[theme]
    summary = category_summary(lines)
    categories = list(summary.index)
    values = summary["gmv"].to_numpy(dtype=float)
    shares = summary["share"].to_numpy(dtype=float)
    bar_colors = [CATEGORY_COLORS.get(category, colors["muted"]) for category in categories]
    bars = ax.barh(categories, values, color=bar_colors, edgecolor=colors["fig"], height=0.62)
    for bar, value, share in zip(bars, values, shares, strict=True):
        ax.text(
            value + max(values) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{value:,.0f}（{share:.1%}）",
            va="center",
            color=colors["text"],
            fontsize=9,
        )
    for bar, category in zip(bars, categories, strict=True):
        if category == "未匹配":
            bar.set_hatch("//")
    ax.set_xlim(0, max(values) * 1.32)
    ax.set_xlabel("成交额（元，仅已完成且金额完整）")
    ax.set_title(f"品类成交额（n={len(amount_lines(lines))}）")
    ax.invert_yaxis()
    ax.grid(True, axis="x", color=colors["grid"], linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)


def plot_sorted_amounts(ax: Axes, lines: pd.DataFrame, theme: str = "light") -> None:
    """排序点图：看尾部集中度与 IQR 上界标出的 4 条 840。"""
    colors = THEMES[theme]
    amounts = amount_lines(lines)["amount"].sort_values().to_numpy(dtype=float)
    stats = summary_stats(pd.Series(amounts))
    rank = np.arange(1, len(amounts) + 1)
    outlier_mask = amounts > stats["upper_fence"]
    ax.scatter(
        rank[~outlier_mask],
        amounts[~outlier_mask],
        s=30,
        color=colors["accent"],
        label="常规明细",
    )
    ax.scatter(
        rank[outlier_mask],
        amounts[outlier_mask],
        s=52,
        color=colors["warn"],
        edgecolors=colors["fig"],
        linewidths=0.6,
        label="IQR 标出的离群点",
    )
    ax.axhline(
        stats["upper_fence"],
        color=colors["text"],
        linestyle="--",
        linewidth=1.2,
        label=f"IQR 上界 {stats['upper_fence']:.2f}",
    )
    total = float(amounts.sum())
    tail_total = float(amounts[outlier_mask].sum())
    ax.annotate(
        f"4 条 840 = {tail_total:,.0f} 元\n占 GMV {tail_total / total:.1%}",
        xy=(len(amounts) - 1, 840.0),
        xytext=(21.0, 650.0),
        color=colors["text"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": colors["spine"], "linewidth": 1.0},
    )
    ax.set_xlim(0, len(amounts) + 1)
    ax.set_ylim(0, 900)
    ax.set_xlabel("排序后的明细（1–39）")
    ax.set_ylabel("金额（元）")
    ax.set_title("排序金额：尾部与 IQR 上界")
    _legend(ax, theme, loc="upper left", fontsize=8)


def _save(fig: Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    fig.savefig(path.with_suffix(".svg"), bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


CHART_BUILDERS = {
    "fig-22-2-amount-hist": plot_amount_histogram,
    "fig-22-3-amount-box": plot_amount_box_by_category,
    "fig-22-4-price-quantity": plot_price_quantity_scatter,
    "fig-22-5-sorted-amount": plot_sorted_amounts,
    "fig-22-6-category-gmv": plot_category_gmv,
}


def create_all_charts(lines: pd.DataFrame, out_dir: Path, theme: str = "light") -> list[Path]:
    """生成 5 张图，返回文件路径；文件名带主题后缀。"""
    configure_fonts()
    paths: list[Path] = []
    for name, builder in CHART_BUILDERS.items():
        fig, ax = plt.subplots(figsize=(7.2, 4.2))
        apply_theme(fig, ax, theme)
        builder(ax, lines, theme)
        path = out_dir / f"{name}-{theme}.png"
        _save(fig, path)
        paths.append(path)
    return paths


if __name__ == "__main__":
    data, _ = load_dataset()
    create_all_charts(data, Path("exports"), "light")
