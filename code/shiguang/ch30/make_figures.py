"""第 30 章书内图：线性拟合/残差、损失曲线、Sigmoid 与决策边界。

运行 `python make_figures.py` 会把 3 组 light/dark SVG 写到
`book/assets/images/ch30/`。图中的曲线由本文件计算，不是手工贴图。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from data import demo_linear
from linear import train_linear
from logistic import sigmoid

plt.switch_backend("Agg")

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/ch30"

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
        "bad": "#dc2626",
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
        "bad": "#f87171",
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


def _style(ax, theme: dict[str, str]) -> None:
    ax.set_facecolor(theme["bg"])
    ax.tick_params(colors=theme["fg"], labelsize=10)
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.grid(True, color=theme["grid"], linewidth=0.6, alpha=0.5)


def _save(fig, name: str, theme_name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        OUT_DIR / f"{name}-{theme_name}.svg",
        format="svg",
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)


def plot_linear_fit(theme_name: str, theme: dict[str, str]) -> None:
    table = demo_linear()
    x = table["x"].to_numpy()
    y = table["y"].to_numpy()
    pred = table["pred"].to_numpy()

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    fig.patch.set_facecolor(theme["bg"])
    _style(ax, theme)
    ax.plot(x, pred, color=theme["accent"], linewidth=2.4, label="拟合线 ŷ=2x+1")
    ax.scatter(x, y, color=theme["bad"], s=70, zorder=3, label="实际成交价")
    for xi, yi, pi in zip(x, y, pred, strict=True):
        ax.plot([xi, xi], [pi, yi], color=theme["warn"], linewidth=1.6, linestyle="--")
    ax.set_xlabel("x（教学用特征）", color=theme["fg"])
    ax.set_ylabel("y（教学用标签）", color=theme["fg"])
    ax.set_ylim(2, 9)
    ax.legend(frameon=False, labelcolor=theme["fg"], fontsize=10)
    ax.set_title("线性回归：残差是竖线，平方后求和就是 MSE", color=theme["fg"], fontsize=13)
    _save(fig, "fig-30-1-linear-fit", theme_name)


def plot_loss_curves(theme_name: str, theme: dict[str, str]) -> None:
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([3.0, 5.0, 8.0])
    slow = train_linear(x, y, lr=0.01, n_iter=200)
    fast = train_linear(x, y, lr=1.5, n_iter=200)

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    fig.patch.set_facecolor(theme["bg"])
    _style(ax, theme)
    slow_loss = np.maximum(np.asarray(slow.losses), 1e-12)
    fast_loss = np.maximum(np.asarray(fast.losses), 1e-12)
    ax.plot(slow_loss, color=theme["accent"], linewidth=2.2, label="学习率 0.01：下降慢")
    ax.plot(fast_loss, color=theme["bad"], linewidth=2.2, label="学习率 1.5：发散/震荡")
    ax.set_yscale("log")
    ax.set_xlabel("迭代次数", color=theme["fg"])
    ax.set_ylabel("训练损失（对数轴）", color=theme["fg"])
    ax.set_title("同一份 3 行小表，学习率改变损失曲线", color=theme["fg"], fontsize=13)
    ax.legend(frameon=False, labelcolor=theme["fg"], fontsize=10)
    _save(fig, "fig-30-2-loss-curves", theme_name)


def plot_sigmoid_boundary(theme_name: str, theme: dict[str, str]) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.3))
    fig.patch.set_facecolor(theme["bg"])
    for ax in (ax1, ax2):
        _style(ax, theme)

    z = np.linspace(-6, 6, 240)
    ax1.plot(z, sigmoid(z), color=theme["accent"], linewidth=2.4)
    ax1.axhline(0.5, color=theme["muted"], linewidth=1.0, linestyle=":")
    ax1.axvline(0.0, color=theme["muted"], linewidth=1.0, linestyle=":")
    ax1.set_xlabel("线性分数 z", color=theme["fg"])
    ax1.set_ylabel("概率 p", color=theme["fg"])
    ax1.set_title("Sigmoid：z=0 时 p=0.5", color=theme["fg"], fontsize=12)

    rng = np.random.default_rng(7)
    x1 = np.concatenate([rng.normal(-1.2, 0.5, 35), rng.normal(1.2, 0.5, 35)])
    x2 = -x1 + rng.normal(0.0, 0.7, 70)
    labels = np.array([0] * 35 + [1] * 35)
    ax2.scatter(x1[labels == 0], x2[labels == 0], color=theme["accent"], s=28, alpha=0.75)
    ax2.scatter(x1[labels == 1], x2[labels == 1], color=theme["bad"], s=28, alpha=0.75)
    grid = np.linspace(-3, 3, 50)
    ax2.plot(grid, -grid, color=theme["ok"], linewidth=2.4, linestyle="--")
    ax2.set_xlabel("特征 1（标准化后，示意）", color=theme["fg"])
    ax2.set_ylabel("特征 2（标准化后，示意）", color=theme["fg"])
    ax2.set_title("决策边界 z=0：一侧报正，另一侧报负", color=theme["fg"], fontsize=12)

    fig.tight_layout()
    _save(fig, "fig-30-3-sigmoid-boundary", theme_name)


def main() -> None:
    for theme_name, theme in THEMES.items():
        plot_linear_fit(theme_name, theme)
        plot_loss_curves(theme_name, theme)
        plot_sigmoid_boundary(theme_name, theme)
    print(f"figures: {OUT_DIR}")


if __name__ == "__main__":
    main()
