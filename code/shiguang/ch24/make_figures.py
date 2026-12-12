"""第 24 章书内图：二项 PMF、采样模拟、贝叶斯树、熵曲线。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from load import load_dataset
from probability import binomial_pmf
from sampling import running_proportion, simulate_completion_counts

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "grid": "#d1d5db",
        "accent": "#2563eb",
        "muted": "#6b7280",
        "box": "#eff6ff",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "grid": "#374151",
        "accent": "#60a5fa",
        "muted": "#9ca3af",
        "box": "#1f2937",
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


def plot_binomial_pmf(
    n: int,
    p: float,
    observed: int,
    theme_name: str,
) -> Figure:
    theme = THEMES[theme_name]
    start = max(0, observed - 8)
    end = min(n, observed + 8)
    ks = np.arange(start, end + 1)
    probs = np.array([binomial_pmf(int(k), n, p) for k in ks])

    fig, ax = plt.subplots(figsize=(8.0, 4.6), facecolor=theme["bg"])
    _style_axis(ax, theme)
    colors = [theme["accent"] if int(k) == observed else theme["muted"] for k in ks]
    bars = ax.bar(ks, probs, color=colors, width=0.75)
    for bar, k, probability in zip(bars, ks, probs):
        if int(k) == observed:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                probability + max(probs) * 0.03,
                f"P({observed})={probability:.3f}",
                ha="center",
                va="bottom",
                color=theme["fg"],
                fontsize=9,
            )
    ax.axvline(observed, color=theme["accent"], linewidth=1.2, linestyle="--")
    ax.set_xlabel("44 个订单中的完成数 k", color=theme["fg"])
    ax.set_ylabel("概率 P(X=k)", color=theme["fg"])
    ax.set_title(
        f"二项分布：n={n}，p={p:.3f}；竖线是观测到的 {observed}",
        color=theme["fg"],
        pad=12,
    )
    ax.set_ylim(0.0, float(max(probs)) * 1.22)
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def plot_sampling(
    counts: np.ndarray,
    running: np.ndarray,
    p: float,
    observed: int,
    theme_name: str,
) -> Figure:
    theme = THEMES[theme_name]
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.4), facecolor=theme["bg"])

    left, right = axes
    _style_axis(left, theme)
    bins = np.arange(-0.5, max(int(counts.max()), observed) + 1.5, 1.0)
    left.hist(counts, bins=bins, color=theme["accent"], alpha=0.75, edgecolor=theme["bg"])
    left.axvline(observed, color=theme["fg"], linewidth=1.2, linestyle="--")
    left.set_xlabel("每批 44 单的完成数", color=theme["fg"])
    left.set_ylabel("模拟批次数量", color=theme["fg"])
    left.set_title("1,000 批模拟：完成数会变", color=theme["fg"], pad=10)
    left.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)

    _style_axis(right, theme)
    right.plot(np.arange(1, len(running) + 1), running, color=theme["accent"], linewidth=1.2)
    right.axhline(p, color=theme["fg"], linewidth=1.0, linestyle="--")
    right.set_xlabel("累计订单数", color=theme["fg"])
    right.set_ylabel("累计完成比例", color=theme["fg"])
    right.set_title("样本越大，比例越靠近 p", color=theme["fg"], pad=10)
    right.set_ylim(max(0.0, p - 0.18), min(1.0, p + 0.18))
    right.grid(color=theme["grid"], linewidth=0.6, alpha=0.7)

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
) -> None:
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops={"arrowstyle": "-|>", "color": theme["muted"], "linewidth": 1.1},
    )


def plot_bayes_tree(theme_name: str) -> Figure:
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(11.0, 5.4), facecolor=theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    _box(ax, 0.02, 0.41, 0.15, 0.18, "10,000\n件商品", theme)
    _box(ax, 0.26, 0.69, 0.18, 0.16, "风险 100\n(先验 1%)", theme)
    _box(ax, 0.26, 0.15, 0.18, 0.16, "安全 9,900\n(99%)", theme)
    _box(ax, 0.56, 0.81, 0.19, 0.13, "标记 90\n(敏感度 90%)", theme, highlight=True)
    _box(ax, 0.56, 0.61, 0.19, 0.12, "漏掉 10", theme)
    _box(ax, 0.56, 0.26, 0.19, 0.13, "误标 495\n(假阳性 5%)", theme, highlight=True)
    _box(ax, 0.56, 0.06, 0.19, 0.12, "未标记 9,405", theme)
    summary_text = "标记共 585\n真风险 90\n\nP(风险|标记)\n= 15.4%"
    _box(ax, 0.81, 0.39, 0.17, 0.28, summary_text, theme, highlight=True)

    _arrow(ax, (0.17, 0.50), (0.26, 0.77), theme)
    _arrow(ax, (0.17, 0.50), (0.26, 0.23), theme)
    _arrow(ax, (0.44, 0.77), (0.56, 0.87), theme)
    _arrow(ax, (0.44, 0.77), (0.56, 0.67), theme)
    _arrow(ax, (0.44, 0.23), (0.56, 0.32), theme)
    _arrow(ax, (0.44, 0.23), (0.56, 0.12), theme)

    ax.set_title(
        "贝叶斯基础率示例：90% 灵敏度不等于 90% 命中（构造示例）",
        color=theme["fg"],
        pad=12,
    )
    fig.tight_layout()
    return fig


def plot_entropy(theme_name: str) -> Figure:
    theme = THEMES[theme_name]
    probabilities = np.linspace(0.001, 0.999, 500)
    with np.errstate(divide="ignore", invalid="ignore"):
        values = -probabilities * np.log2(probabilities) - (1.0 - probabilities) * np.log2(
            1.0 - probabilities
        )
    values = np.nan_to_num(values)

    fig, ax = plt.subplots(figsize=(8.0, 4.6), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.plot(probabilities, values, color=theme["accent"], linewidth=2.0)
    for p_value, label in ((0.5, "0.5, 1 bit"), (0.8, "0.8, 0.722 bit")):
        h_value = -p_value * np.log2(p_value) - (1.0 - p_value) * np.log2(1.0 - p_value)
        ax.scatter([p_value], [h_value], color=theme["fg"], s=28, zorder=3)
        ax.annotate(
            label,
            (p_value, h_value),
            textcoords="offset points",
            xytext=(8, 8),
            fontsize=9,
            color=theme["fg"],
        )
    ax.annotate(
        "p=0.8, q=0.5\nH(p,q)=1.000\nKL=0.278",
        (0.8, 0.722),
        textcoords="offset points",
        xytext=(-160, -56),
        fontsize=8.5,
        color=theme["muted"],
        arrowprops={"arrowstyle": "->", "color": theme["muted"], "linewidth": 0.8},
    )
    ax.set_xlabel("p = P(X=1)", color=theme["fg"])
    ax.set_ylabel("熵 H(p)（bits）", color=theme["fg"])
    ax.set_title("Bernoulli 熵在 p=0.5 最大", color=theme["fg"], pad=12)
    ax.set_ylim(0.0, 1.08)
    ax.grid(color=theme["grid"], linewidth=0.6, alpha=0.7)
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
    """生成 4 张图 × light/dark；可选写出书内同名 SVG。"""
    _setup_fonts()
    _, report = load_dataset()
    n = report["order_structure"]["orders"]
    p = report["order_completed_rate"]
    observed = report["order_structure"]["completed_orders"]
    rng = np.random.default_rng(42)
    counts = simulate_completion_counts(n_orders=n, p=p, trials=1000, rng=rng)
    running = running_proportion(p, 5000, rng=rng)
    if book_dir is not None:
        book_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for theme_name in THEMES:
        binomial = plot_binomial_pmf(n, p, observed, theme_name)
        paths.extend(
            _save_figure(
                binomial,
                out_dir,
                f"fig-24-1-binomial-pmf-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-24-1-binomial-pmf",
            )
        )
        plt.close(binomial)

        bayes_tree = plot_bayes_tree(theme_name)
        paths.extend(
            _save_figure(
                bayes_tree,
                out_dir,
                f"fig-24-2-bayes-tree-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-24-2-bayes-tree",
            )
        )
        plt.close(bayes_tree)

        sampling = plot_sampling(counts, running, p, observed, theme_name)
        paths.extend(
            _save_figure(
                sampling,
                out_dir,
                f"fig-24-3-sampling-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-24-3-sampling",
            )
        )
        plt.close(sampling)

        entropy_plot = plot_entropy(theme_name)
        paths.extend(
            _save_figure(
                entropy_plot,
                out_dir,
                f"fig-24-4-entropy-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-24-4-entropy",
            )
        )
        plt.close(entropy_plot)
    return paths
