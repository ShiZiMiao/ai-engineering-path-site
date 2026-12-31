"""第 25 章书内图：抽样分布、CI 覆盖率、2×2 差异、A/B 决策、bootstrap。"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle

from experiments import ABConfig, simulate_ab, summarize_ab
from inference import (
    coverage_simulation,
    exact_coverage,
    mean_ci_t,
    proportion_se,
    risk_difference_ci,
)
from load import load_dataset
from resampling import bootstrap_ci

plt.switch_backend("Agg")

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "grid": "#d1d5db",
        "accent": "#2563eb",
        "muted": "#6b7280",
        "box": "#eff6ff",
        "warn": "#b45309",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "grid": "#374151",
        "accent": "#60a5fa",
        "muted": "#9ca3af",
        "box": "#1f2937",
        "warn": "#fbbf24",
    },
}


def _setup_fonts() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "PingFang SC",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def _style_axis(ax: Axes, theme: dict[str, str]) -> None:
    ax.set_facecolor(theme["bg"])
    ax.tick_params(colors=theme["fg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])


def plot_sampling_se(
    p: float,
    n: int,
    observed: int,
    se: float,
    theme_name: str,
) -> Figure:
    """抽样分布的正态近似：标出观测值与 ±1.96 SE；不冒充模拟直方图。"""
    theme = THEMES[theme_name]
    x = np.linspace(max(0.0, p - 4.0 * se), min(1.0, p + 4.0 * se), 400)
    density = np.exp(-0.5 * ((x - p) / se) ** 2) / (se * np.sqrt(2.0 * np.pi))
    fig, ax = plt.subplots(figsize=(8.4, 4.6), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.plot(x, density, color=theme["accent"], linewidth=2.2)
    ax.fill_between(x, density, color=theme["accent"], alpha=0.16)
    ax.axvline(p, color=theme["fg"], linewidth=1.4, linestyle="--")
    ax.axvspan(p - 1.96 * se, p + 1.96 * se, color=theme["accent"], alpha=0.10)
    ax.annotate(
        f"观测 32/44={observed / n:.3f}\n1.96×SE≈{1.96 * se:.3f}",
        xy=(observed / n, float(density.max()) * 0.35),
        xytext=(observed / n - 0.17, float(density.max()) * 0.72),
        color=theme["fg"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": theme["muted"], "linewidth": 0.9},
    )
    ax.set_xlabel("完成率", color=theme["fg"])
    ax.set_ylabel("密度（示意）", color=theme["fg"])
    ax.set_title(
        f"抽样分布（正态近似）：n={n}，p={p:.3f}，SE≈{se:.3f}",
        color=theme["fg"],
        pad=12,
    )
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def plot_ci_coverage(p: float, n: int, theme_name: str) -> Figure:
    """名义 95% 与实际覆盖率：正态、Wilson 精确值与 1,000 次模拟。"""
    theme = THEMES[theme_name]
    normal_exact = exact_coverage(p, n=n, method="normal")
    wilson_exact = exact_coverage(p, n=n, method="wilson")
    simulated = coverage_simulation(p, n=n, trials=1000, seed=42)["coverage"]
    labels = ["名义 95%", "正态实际", "Wilson 实际", "1,000 次模拟"]
    values = [0.95, normal_exact, wilson_exact, simulated]
    colors = [theme["muted"], theme["warn"], theme["accent"], theme["accent"]]
    fig, ax = plt.subplots(figsize=(8.4, 4.6), facecolor=theme["bg"])
    _style_axis(ax, theme)
    bars = ax.bar(labels, values, color=colors, width=0.62, alpha=0.85)
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.004,
            f"{value:.4f}",
            ha="center",
            va="bottom",
            color=theme["fg"],
            fontsize=10,
        )
    ax.axhline(0.95, color=theme["fg"], linewidth=1.1, linestyle="--")
    ax.set_ylim(0.86, 0.98)
    ax.set_ylabel("覆盖率", color=theme["fg"])
    ax.set_title(
        f"名义 95% ≠ 实际覆盖率（n={n}，p={p:.3f}）",
        color=theme["fg"],
        pad=12,
    )
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def plot_difference_ci(theme_name: str) -> Figure:
    """2×2 差异 2.2pp 与很宽的 95% CI；注明区间无效。"""
    theme = THEMES[theme_name]
    result = risk_difference_ci(16, 20, 28, 36)
    diff = result["diff"]
    low = result["low"]
    high = result["high"]
    fig, ax = plt.subplots(figsize=(8.4, 4.2), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.errorbar(
        [diff * 100],
        [1],
        xerr=[[(diff - low) * 100], [(high - diff) * 100]],
        fmt="o",
        color=theme["accent"],
        ecolor=theme["accent"],
        capsize=6,
        markersize=7,
    )
    ax.axvline(0.0, color=theme["fg"], linewidth=1.2, linestyle="--")
    ax.set_yticks([1])
    ax.set_yticklabels(["数码 − 非数码"], color=theme["fg"])
    ax.set_xlabel("完成率差异（百分点）", color=theme["fg"])
    ax.set_title(
        f"2×2 差异 {diff * 100:.1f}pp，95% CI [{low * 100:.1f}, {high * 100:.1f}]pp",
        color=theme["fg"],
        pad=12,
    )
    ax.text(
        0.02,
        0.06,
        "56 条明细来自 44 个订单，观测不独立；区间仅作计算演示",
        transform=ax.transAxes,
        color=theme["warn"],
        fontsize=9,
    )
    ax.grid(axis="x", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def _box(
    ax: Axes,
    x: float,
    y: float,
    width: float,
    height: float,
    text: str,
    theme: dict[str, str],
    highlight: bool = False,
) -> None:
    edge = theme["accent"] if highlight else theme["grid"]
    linewidth = 2.0 if highlight else 1.0
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        facecolor=theme["box"],
        edgecolor=edge,
        linewidth=linewidth,
    )
    ax.add_patch(patch)
    ax.text(
        x + width / 2,
        y + height / 2,
        text,
        ha="center",
        va="center",
        color=theme["fg"],
        fontsize=9.5,
        linespacing=1.4,
    )


def _arrow(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    theme: dict[str, str],
    label: str = "",
) -> None:
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops={"arrowstyle": "-|>", "color": theme["muted"], "linewidth": 1.1},
    )
    if label:
        ax.text(
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2 + 0.02,
            label,
            ha="center",
            va="bottom",
            color=theme["muted"],
            fontsize=8.5,
        )


def plot_ab_decision(theme_name: str) -> Figure:
    """A/B 决策表：统计门槛、业务阈值、护栏三层；附一次复跑的摘要。"""
    theme = THEMES[theme_name]
    summary = summarize_ab(simulate_ab(ABConfig()))
    fig, ax = plt.subplots(figsize=(11.0, 5.4), facecolor=theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    headers = ["p < 0.05?", "CI 下界 ≥ 1pp?", "退款率变差?", "决策"]
    rows = [
        ["否", "—", "—", "继续实验/加样本"],
        ["是", "否", "—", "统计显著但未过阈值：继续评估"],
        ["是", "是", "是", "不上线：护栏变差"],
        ["是", "是", "否", "上线并监控"],
    ]
    x_left = 0.02
    y_top = 0.72
    width = 0.22
    row_height = 0.11
    for col, header in enumerate(headers):
        ax.add_patch(
            Rectangle(
                (x_left + col * width, y_top),
                width - 0.005,
                row_height,
                facecolor=theme["accent"],
                edgecolor=theme["grid"],
                alpha=0.20,
            )
        )
        ax.text(
            x_left + col * width + width / 2,
            y_top + row_height / 2,
            header,
            ha="center",
            va="center",
            color=theme["fg"],
            fontsize=9.5,
        )
    for row, values in enumerate(rows):
        y = y_top - (row + 1) * row_height
        for col, value in enumerate(values):
            ax.add_patch(
                Rectangle(
                    (x_left + col * width, y),
                    width - 0.005,
                    row_height,
                    facecolor=theme["box"],
                    edgecolor=theme["grid"],
                )
            )
            ax.text(
                x_left + col * width + width / 2,
                y + row_height / 2,
                value,
                ha="center",
                va="center",
                color=theme["fg"],
                fontsize=9,
                wrap=True,
            )

    actual = (
        f"本次复跑（seed=42）：control={int(summary['x_control'])}/"
        f"{int(summary['n_control'])}={summary['p_control']:.2%}，"
        f"treatment={int(summary['x_treatment'])}/{int(summary['n_treatment'])}="
        f"{summary['p_treatment']:.2%}；diff={summary['diff'] * 100:.2f}pp；"
        f"95% CI [{summary['ci_low'] * 100:.2f}, {summary['ci_high'] * 100:.2f}]pp；"
        f"p={summary['p_value']:.4f}；护栏未模拟 → ship_pending_guardrail"
    )
    ax.text(
        0.02,
        0.16,
        actual,
        color=theme["fg"],
        fontsize=8.8,
        va="top",
        wrap=True,
    )
    ax.text(
        0.02,
        0.05,
        "统计门槛通过不等于最终上线：护栏（退款率）要另查设计单，本章不模拟。",
        color=theme["warn"],
        fontsize=8.5,
        va="top",
    )
    ax.set_title(
        "A/B 决策表：先看显著性，再看业务阈值与护栏",
        color=theme["fg"],
        pad=12,
    )
    fig.tight_layout()
    return fig


def plot_bootstrap(amounts: np.ndarray, theme_name: str) -> Figure:
    """bootstrap 与 t 区间并排：位置不同，不画假的 3,000 次直方图。"""
    theme = THEMES[theme_name]
    result = bootstrap_ci(amounts, np.mean, n_resamples=10_000, seed=42)
    t_result = mean_ci_t(amounts)
    fig, ax = plt.subplots(figsize=(8.4, 4.2), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.plot([result["low"], result["high"]], [2, 2], color=theme["accent"], linewidth=3)
    ax.plot([t_result["low"], t_result["high"]], [1, 1], color=theme["warn"], linewidth=3)
    ax.scatter([result["observed"]], [2], color=theme["accent"], s=36, zorder=3)
    ax.scatter([t_result["mean"]], [1], color=theme["warn"], s=36, zorder=3)
    ax.axvline(result["observed"], color=theme["fg"], linewidth=1.1, linestyle="--")
    ax.set_yticks([1, 2])
    ax.set_yticklabels(["t 区间", "bootstrap"], color=theme["fg"])
    ax.set_ylim(0.8, 2.3)
    ax.set_xlim(100.0, 320.0)
    ax.set_xlabel("39 行金额的均值（元）", color=theme["fg"])
    ax.set_title(
        f"bootstrap [{result['low']:.1f}, {result['high']:.1f}]；"
        f"t [{t_result['low']:.1f}, {t_result['high']:.1f}]",
        color=theme["fg"],
        pad=12,
    )
    ax.text(
        result["low"],
        2.14,
        f"{result['low']:.1f}",
        ha="center",
        va="bottom",
        color=theme["accent"],
        fontsize=9,
    )
    ax.text(
        result["high"],
        2.14,
        f"{result['high']:.1f}",
        ha="center",
        va="bottom",
        color=theme["accent"],
        fontsize=9,
    )
    ax.text(
        t_result["low"],
        1.14,
        f"{t_result['low']:.1f}",
        ha="center",
        va="bottom",
        color=theme["warn"],
        fontsize=9,
    )
    ax.text(
        t_result["high"],
        1.14,
        f"{t_result['high']:.1f}",
        ha="center",
        va="bottom",
        color=theme["warn"],
        fontsize=9,
    )
    ax.grid(axis="x", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def _save_figure(
    figure: Figure,
    out_dir: Path,
    png_name: str,
    theme_name: str,
    book_dir: Path | None,
    book_name: str,
) -> list[Path]:
    background = THEMES[theme_name]["bg"]
    png_path = out_dir / png_name
    figure.savefig(png_path, dpi=180, bbox_inches="tight", facecolor=background)
    paths = [png_path]
    if book_dir is not None:
        svg_path = book_dir / f"{book_name}-{theme_name}.svg"
        figure.savefig(svg_path, format="svg", bbox_inches="tight", facecolor=background)
        paths.append(svg_path)
    return paths


def generate_all(out_dir: Path, book_dir: Path | None = None) -> list[Path]:
    """生成 5 张图 × light/dark；可选写出书内同名 SVG。"""
    _setup_fonts()
    lines, report = load_dataset()
    n = report["order_structure"]["orders"]
    p = report["order_completed_rate"]
    observed = report["order_structure"]["completed_orders"]
    se = proportion_se(observed, n)
    amounts = (
        lines.loc[lines["status"].eq("已完成") & lines["amount"].notna(), "amount"]
        .astype(float)
        .to_numpy()
    )
    if book_dir is not None:
        book_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for theme_name in THEMES:
        figures = [
            (
                plot_sampling_se(p, n, observed, se, theme_name),
                "fig-25-1-sampling-se",
            ),
            (plot_ci_coverage(p, n, theme_name), "fig-25-2-ci-coverage"),
            (plot_difference_ci(theme_name), "fig-25-3-difference-ci"),
            (plot_ab_decision(theme_name), "fig-25-4-ab-decision"),
            (plot_bootstrap(amounts, theme_name), "fig-25-5-bootstrap"),
        ]
        for figure, stem in figures:
            paths.extend(
                _save_figure(
                    figure,
                    out_dir,
                    f"{stem}-{theme_name}.png",
                    theme_name,
                    book_dir,
                    stem,
                )
            )
            plt.close(figure)
    return paths
