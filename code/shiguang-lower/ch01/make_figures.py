"""第 1 章书内图：XOR 不可分、隐藏空间、反向传播计算图、训练读数。

运行 `python make_figures.py` 会把 4 组 light/dark SVG 写到
`book/assets/images/chl01/`。图中的曲线/边界由本文件计算；示意图中的具体
读数和边界形状随 seed/机器略有差异。本会话未执行本脚本，仓库里的 SVG 为
按同一口径手绘的示意版；复跑会覆盖它们。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from data import xor_data
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from nn_numpy import forward, init_params, train

plt.switch_backend("Agg")

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl01"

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


def _style(ax: plt.Axes, theme: dict[str, str]) -> None:
    """统一坐标轴配色。"""
    ax.set_facecolor(theme["bg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.tick_params(colors=theme["muted"], labelsize=10)
    ax.grid(color=theme["grid"], linewidth=0.6, alpha=0.6)


def _save(fig: plt.Figure, name: str, theme_name: str) -> None:
    """保存一组 light/dark SVG。"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}-{theme_name}.svg"
    fig.savefig(path, format="svg", facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def fig_xor(theme: dict[str, str], theme_name: str) -> None:
    """XOR 四点与两条候选直线。"""
    x, y = xor_data()
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    fig.patch.set_facecolor(theme["bg"])
    _style(ax, theme)

    colors = [theme["bad"] if int(v) == 0 else theme["accent"] for v in y.ravel()]
    ax.scatter(x[:, 0], x[:, 1], c=colors, s=180, edgecolors=theme["bg"], linewidths=1.5)

    for (px, py), label in zip(x, y.ravel()):
        offset = 0.06
        ax.text(
            px + offset,
            py + offset,
            f"({int(px)},{int(py)}) y={int(label)}",
            color=theme["fg"],
            fontsize=11,
        )

    ax.plot([-0.1, 1.1], [0.5, 0.5], "--", color=theme["muted"], linewidth=1.5)
    ax.plot([-0.1, 1.1], [-0.1, 1.1], ":", color=theme["muted"], linewidth=1.5)
    ax.text(0.52, 0.58, "候选线 1", color=theme["muted"], fontsize=10)
    ax.text(0.18, 0.82, "候选线 2", color=theme["muted"], fontsize=10)

    ax.set_xlim(-0.1, 1.1)
    ax.set_ylim(-0.1, 1.1)
    ax.set_xlabel("x1", color=theme["fg"])
    ax.set_ylabel("x2", color=theme["fg"])
    ax.set_title("XOR：同色点在对角，一条直线分不开", color=theme["fg"], fontsize=14)
    ax.set_aspect("equal")
    fig.tight_layout()
    _save(fig, "fig-01-1-xor", theme_name)


def fig_hidden(theme: dict[str, str], theme_name: str) -> None:
    """原空间与隐藏空间并排；手工权重把 XOR 变成线性可分。"""
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4))
    fig.patch.set_facecolor(theme["bg"])

    left, right = axes
    _style(left, theme)
    _style(right, theme)

    original = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
    labels = np.array([0, 1, 1, 0])
    colors = [theme["bad"] if v == 0 else theme["accent"] for v in labels]
    left.scatter(original[:, 0], original[:, 1], c=colors, s=140, edgecolors=theme["bg"])
    for (px, py), label in zip(original, labels):
        left.text(px + 0.05, py + 0.05, str(label), color=theme["fg"], fontsize=11)
    left.set_xlim(-0.1, 1.1)
    left.set_ylim(-0.1, 1.1)
    left.set_aspect("equal")
    left.set_xlabel("x1", color=theme["fg"])
    left.set_ylabel("x2", color=theme["fg"])
    left.set_title("原空间：一条线不够", color=theme["fg"], fontsize=13)
    left.text(
        0.02,
        -0.28,
        "h1 = OR：w=(1,1), b=-0.5\nh2 = NAND：w=(-1,-1), b=1.5\ny = AND：w=(1,1), b=-1.5",
        transform=left.transAxes,
        color=theme["muted"],
        fontsize=9,
        va="top",
    )

    hidden = np.array([[0.0, 1.0], [1.0, 1.0], [1.0, 0.0]])
    hidden_labels = np.array([0, 1, 0])
    hidden_colors = [theme["bad"] if v == 0 else theme["accent"] for v in hidden_labels]
    right.scatter(
        hidden[:, 0],
        hidden[:, 1],
        c=hidden_colors,
        s=140,
        edgecolors=theme["bg"],
        linewidths=1.2,
    )
    right.text(0.02, 1.05, "0", color=theme["bad"], fontsize=11)
    right.text(1.02, 1.05, "1（两个点）", color=theme["accent"], fontsize=11)
    right.text(1.02, -0.05, "0", color=theme["bad"], fontsize=11)
    right.plot([0.5, 1.0], [1.0, 0.5], color=theme["ok"], linewidth=2)
    right.text(0.62, 0.72, "h1 + h2 = 1.5", color=theme["ok"], fontsize=10)
    right.set_xlim(-0.1, 1.25)
    right.set_ylim(-0.1, 1.15)
    right.set_aspect("equal")
    right.set_xlabel("h1", color=theme["fg"])
    right.set_ylabel("h2", color=theme["fg"])
    right.set_title("隐藏空间：一条线就够了", color=theme["fg"], fontsize=13)

    fig.suptitle("隐藏层把四个点换到新坐标", color=theme["fg"], fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    _save(fig, "fig-01-2-hidden-space", theme_name)


def fig_backprop(theme: dict[str, str], theme_name: str) -> None:
    """计算图：前向数值 + 反向局部导数。"""
    fig, ax = plt.subplots(figsize=(9.4, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title("反向传播：从损失往回乘局部导数", color=theme["fg"], fontsize=14)

    boxes = [
        (0.2, 2.4, 1.2, 1.2, "x", "(0,1)"),
        (1.8, 2.4, 1.7, 1.2, "z1 = xW1+b1", "(2.00, 2.00)"),
        (3.8, 2.4, 1.4, 1.2, "a1 = sigmoid(z1)", "(0.881, 0.881)"),
        (5.5, 2.4, 1.8, 1.2, "z2 = a1W2+b2", "1.046"),
        (7.6, 2.4, 1.3, 1.2, "a2 = sigmoid(z2)", "0.740"),
        (9.1, 2.4, 0.7, 1.2, "L", "0.301"),
    ]
    for x0, y0, w, h, title, value in boxes:
        patch = FancyBboxPatch(
            (x0, y0),
            w,
            h,
            boxstyle="round,pad=0.03",
            facecolor=theme["box"],
            edgecolor=theme["accent"],
            linewidth=1.4,
        )
        ax.add_patch(patch)
        ax.text(
            x0 + w / 2,
            y0 + h * 0.66,
            title,
            ha="center",
            va="center",
            color=theme["fg"],
            fontsize=9,
        )
        ax.text(
            x0 + w / 2,
            y0 + h * 0.28,
            value,
            ha="center",
            va="center",
            color=theme["muted"],
            fontsize=8,
        )

    for left, right in zip(boxes[:-1], boxes[1:]):
        start = (left[0] + left[2], left[1] + left[3] / 2)
        end = (right[0], right[1] + right[3] / 2)
        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle="->",
            mutation_scale=12,
            color=theme["accent"],
            linewidth=1.4,
        )
        ax.add_patch(arrow)

    ax.text(0.2, 1.6, "delta2 = a2 - y = -0.260", color=theme["bad"], fontsize=9)
    ax.text(3.8, 1.6, "delta1 = (-0.109, -0.109)", color=theme["bad"], fontsize=9)
    ax.text(1.8, 0.9, "dW1, db1", color=theme["bad"], fontsize=9)
    ax.text(5.5, 0.9, "dW2, db2", color=theme["bad"], fontsize=9)

    ax.text(
        0.2,
        0.2,
        "单点 x=(0,1), y=1, n=1；梯度按 1/n 口径。反向传播只算梯度，"
        "参数更新是下一步：W <- W - lr*dW。",
        color=theme["muted"],
        fontsize=9,
    )
    fig.tight_layout()
    _save(fig, "fig-01-3-backprop", theme_name)


def _boundary(ax: plt.Axes, params: dict[str, np.ndarray], theme: dict[str, str]) -> None:
    """画 2-2-1 网络在二维平面上的 0.5 边界与四个点。"""
    xs = np.linspace(-0.1, 1.1, 80)
    ys = np.linspace(-0.1, 1.1, 80)
    xx, yy = np.meshgrid(xs, ys)
    grid = np.column_stack([xx.ravel(), yy.ravel()])
    probs, _ = forward(params, grid)
    probs = probs.reshape(xx.shape)
    ax.contourf(
        xx,
        yy,
        probs,
        levels=[0.0, 0.5, 1.0],
        colors=[theme["box"], theme["accent"]],
        alpha=0.18,
    )
    ax.contour(xx, yy, probs, levels=[0.5], colors=[theme["accent"]], linewidths=1.6)
    x, y = xor_data()
    colors = [theme["bad"] if int(v) == 0 else theme["accent"] for v in y.ravel()]
    ax.scatter(x[:, 0], x[:, 1], c=colors, s=60, edgecolors=theme["bg"], linewidths=1.0)
    ax.set_xlim(-0.1, 1.1)
    ax.set_ylim(-0.1, 1.1)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_aspect("equal")


def fig_training(theme: dict[str, str], theme_name: str) -> None:
    """左侧 loss 曲线；右侧四个 epoch 的决策边界。"""
    x, y = xor_data()
    fig = plt.figure(figsize=(9.6, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    gs = fig.add_gridspec(2, 3, width_ratios=[2.0, 1.0, 1.0], hspace=0.35, wspace=0.25)

    ax_loss = fig.add_subplot(gs[:, 0])
    _style(ax_loss, theme)
    _, losses_normal = train(x, y, epochs=4000, lr=0.5, seed=7)
    _, losses_zero = train(x, y, epochs=1000, lr=0.5, seed=7, zero=True)
    _, losses_big = train(x, y, epochs=1000, lr=10.0, seed=7)
    ax_loss.plot(losses_normal, color=theme["accent"], label="lr=0.5")
    ax_loss.plot(losses_zero, "--", color=theme["muted"], label="全零初始化")
    ax_loss.plot(losses_big, ":", color=theme["bad"], label="lr=10")
    ax_loss.set_ylim(0.0, 0.9)
    ax_loss.set_xlabel("epoch", color=theme["fg"])
    ax_loss.set_ylabel("BCE loss", color=theme["fg"])
    ax_loss.set_title("loss 曲线（示意）", color=theme["fg"], fontsize=12)
    ax_loss.legend(
        facecolor=theme["bg"],
        edgecolor=theme["grid"],
        labelcolor=theme["fg"],
        fontsize=8,
    )

    epochs = [0, 50, 200, 2000]
    for idx, epoch in enumerate(epochs):
        row, col = divmod(idx, 2)
        ax = fig.add_subplot(gs[row, col + 1])
        ax.set_facecolor(theme["bg"])
        if epoch == 0:
            params = init_params(seed=7)
        else:
            params, _ = train(x, y, epochs=epoch, lr=0.5, seed=7)
        _boundary(ax, params, theme)
        ax.set_title(f"epoch {epoch}", color=theme["fg"], fontsize=10)

    fig.suptitle("训练在发生：loss 下降，边界从直线变成曲线", color=theme["fg"], fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    _save(fig, "fig-01-4-training", theme_name)


def main() -> None:
    """生成 4 组 light/dark SVG。"""
    for theme_name, theme in THEMES.items():
        fig_xor(theme, theme_name)
        fig_hidden(theme, theme_name)
        fig_backprop(theme, theme_name)
        fig_training(theme, theme_name)
    print(f"figures: {OUT_DIR}")


if __name__ == "__main__":
    main()
