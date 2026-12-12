"""第 27 章书内图：模型复杂度与过拟合（两联图）。"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from data import make_listings
from fit import design_matrix, fit_lstsq, minmax_apply, minmax_fit, mse, predict
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from split import split_indices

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
        "ok": "#047857",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "grid": "#374151",
        "accent": "#60a5fa",
        "muted": "#9ca3af",
        "box": "#1f2937",
        "warn": "#fbbf24",
        "ok": "#34d399",
    },
}

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Arial Unicode MS",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "path"


def _style_axis(ax: Axes, theme: dict[str, str]) -> None:
    ax.set_facecolor(theme["bg"])
    ax.tick_params(colors=theme["fg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])


def _prepared(seed: int = 42):
    table = make_listings(seed=seed)
    x_raw = table["listed_price"].astype(float)
    y = table["sold_price"].astype(float)
    train_idx, val_idx, test_idx = split_indices(len(x_raw), seed=seed)
    low, high = minmax_fit(x_raw[train_idx])
    x_scaled = minmax_apply(x_raw, low, high)
    return x_raw, x_scaled, y, (train_idx, val_idx, test_idx), (low, high)


def _losses(x: np.ndarray, y: np.ndarray, splits, degree: int) -> tuple[float, float]:
    train_idx, val_idx, _ = splits
    features = design_matrix(x, degree)
    weights = fit_lstsq(features[train_idx], y[train_idx])
    train_loss = mse(y[train_idx], predict(features[train_idx], weights))
    val_loss = mse(y[val_idx], predict(features[val_idx], weights))
    return train_loss, val_loss


def _curve(
    x: np.ndarray,
    y: np.ndarray,
    train_idx: np.ndarray,
    degree: int,
    grid: np.ndarray,
    bounds: tuple[float, float],
) -> np.ndarray:
    low, high = bounds
    features = design_matrix(x, degree)
    weights = fit_lstsq(features[train_idx], y[train_idx])
    grid_scaled = (grid - low) / (high - low)
    return predict(design_matrix(grid_scaled, degree), weights)


def plot_overfitting(theme_name: str, seed: int = 42) -> Figure:
    """左：散点与不同次数的拟合；右：train/val 损失随次数变化。"""
    theme = THEMES[theme_name]
    x_raw, x_scaled, y, splits, bounds = _prepared(seed)
    train_idx, val_idx, test_idx = splits
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(11.0, 4.6), facecolor=theme["bg"])
    _style_axis(ax_left, theme)
    _style_axis(ax_right, theme)

    ax_left.scatter(
        x_raw[train_idx], y[train_idx], s=26, color=theme["muted"], alpha=0.75, label="训练"
    )
    ax_left.scatter(x_raw[val_idx], y[val_idx], s=30, color=theme["warn"], alpha=0.85, label="验证")
    ax_left.scatter(
        x_raw[test_idx], y[test_idx], s=30, color=theme["accent"], alpha=0.85, label="测试"
    )

    grid = np.linspace(x_raw.min() - 4, x_raw.max() + 4, 400)
    for degree, color, style, label in [
        (0, theme["muted"], "--", "0 次（常数）"),
        (1, theme["ok"], "-", "1 次"),
        (21, theme["warn"], "-", "21 次（过拟合）"),
    ]:
        ax_left.plot(
            grid,
            _curve(x_scaled, y, train_idx, degree, grid, bounds),
            color=color,
            linestyle=style,
            linewidth=1.8,
            label=label,
        )
    ax_left.set_xlim(grid.min(), grid.max())
    ax_left.set_ylim(100, 450)
    ax_left.set_xlabel("挂牌价（元）", color=theme["fg"])
    ax_left.set_ylabel("成交价（元）", color=theme["fg"])
    ax_left.grid(color=theme["grid"], linewidth=0.6, alpha=0.6)
    ax_left.legend(
        facecolor=theme["bg"], edgecolor=theme["grid"], labelcolor=theme["fg"], fontsize=8
    )

    degrees = list(range(22))
    train_losses = []
    val_losses = []
    for degree in degrees:
        train_loss, val_loss = _losses(x_scaled, y, splits, degree)
        train_losses.append(train_loss)
        val_losses.append(val_loss)
    ax_right.semilogy(degrees, train_losses, marker="o", color=theme["ok"], label="训练损失")
    ax_right.semilogy(degrees, val_losses, marker="s", color=theme["warn"], label="验证损失")
    ax_right.set_xlabel("多项式次数", color=theme["fg"])
    ax_right.set_ylabel("损失（MSE，对数刻度）", color=theme["fg"])
    ax_right.set_xticks([0, 1, 3, 9, 15, 21])
    ax_right.grid(color=theme["grid"], linewidth=0.6, alpha=0.6)
    ax_right.legend(facecolor=theme["bg"], edgecolor=theme["grid"], labelcolor=theme["fg"])
    ax_right.text(
        0.05, 0.92, "欠拟合", transform=ax_right.transAxes, color=theme["muted"], fontsize=9
    )
    ax_right.text(
        0.78, 0.92, "过拟合", transform=ax_right.transAxes, color=theme["warn"], fontsize=9
    )

    fig.suptitle("次数越高越能贴近训练点；21 次的验证损失反弹", color=theme["fg"], fontsize=11)
    fig.tight_layout()
    return fig


def write_book_figures(exports: Path, book_assets: Path | None, seed: int = 42) -> list[Path]:
    """写 light/dark 两版；SVG 进书内，PNG 进 exports。"""
    exports.mkdir(exist_ok=True)
    paths: list[Path] = []
    for theme_name in ("light", "dark"):
        figure = plot_overfitting(theme_name, seed)
        png_path = exports / f"fig-27-3-overfitting-{theme_name}.png"
        figure.savefig(png_path, dpi=160, facecolor=THEMES[theme_name]["bg"])
        paths.append(png_path)
        if book_assets is not None:
            book_assets.mkdir(parents=True, exist_ok=True)
            svg_path = book_assets / f"fig-27-3-overfitting-{theme_name}.svg"
            figure.savefig(svg_path, format="svg", facecolor=THEMES[theme_name]["bg"])
            paths.append(svg_path)
        plt.close(figure)
    return paths
