"""第 2 章书内图：手写→框架对照、autograd 计算图、数据管道、训练循环、曲线。

运行 `python make_figures.py` 会把 5 组 light/dark SVG 写到
`book/assets/images/chl02/`。图 1–4 是示意图；图 5 由两月牙实跑生成，
并把 train/val 读数写到 `artifacts/ch02_curve.csv`。图 5 已由本脚本实跑
生成；当前 SVG 与 `artifacts/ch02_curve.csv` 来自同一次运行。
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import torch
from dataset import make_loaders
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from model import MLP
from torch import nn
from train import fit, set_seed

plt.switch_backend("Agg")

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl02"
ARTIFACT_DIR = BASE_DIR / "artifacts"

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


def _save(fig: plt.Figure, name: str, theme_name: str) -> None:
    """保存一组 light/dark SVG。"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}-{theme_name}.svg"
    fig.savefig(path, format="svg", facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def _canvas(width: float, height: float, theme: dict[str, str]) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(width, height))
    fig.patch.set_facecolor(theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 5.4)
    ax.axis("off")
    return fig, ax


def _box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    theme: dict[str, str],
    *,
    fontsize: float = 10.5,
    fill: str = "box",
    edge: str = "grid",
    color: str = "fg",
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.2,
        edgecolor=theme[edge],
        facecolor=theme[fill],
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        color=theme[color],
        fontsize=fontsize,
        linespacing=1.25,
    )


def _arrow(
    ax: plt.Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    theme: dict[str, str],
    *,
    color: str = "muted",
    rad: float = 0.0,
) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="->",
            mutation_scale=12,
            linewidth=1.4,
            color=theme[color],
            connectionstyle=f"arc3,rad={rad}",
        )
    )


def fig_mapping(theme: dict[str, str], theme_name: str) -> None:
    """第 1 章手写组件与 PyTorch 组件一一对照。"""
    fig, ax = _canvas(10.0, 5.4, theme)
    ax.text(
        5.0,
        5.1,
        "第 1 章手写 vs PyTorch：数学不变，工具换挡",
        ha="center",
        va="center",
        color=theme["fg"],
        fontsize=15,
        fontweight="bold",
    )
    ax.text(
        2.2, 4.6, "第 1 章：你写的", ha="center", va="center", color=theme["muted"], fontsize=12
    )
    ax.text(
        7.8, 4.6, "第 2 章：框架提供", ha="center", va="center", color=theme["muted"], fontsize=12
    )

    rows = [
        ("数据：X, y ndarray", "Tensor / Dataset"),
        ("参数：params 字典", "nn.Module.parameters()"),
        ("前向：forward()", "model(x)"),
        ("反向：手推 backward()", "loss.backward()"),
        ("更新：W -= lr*dW", "optimizer.step()"),
        ("存取：无", "state_dict"),
    ]
    ys = [4.0, 3.4, 2.8, 2.2, 1.6, 1.0]
    for y, (left, right) in zip(ys, rows):
        _box(ax, 0.3, y, 3.8, 0.48, left, theme)
        _box(ax, 5.9, y, 3.8, 0.48, right, theme, color="accent")

    _arrow(ax, (4.2, 2.5), (5.8, 2.5), theme, color="accent")
    ax.text(5.0, 2.7, "换工具", ha="center", va="bottom", color=theme["accent"], fontsize=11)
    ax.text(
        5.0,
        0.35,
        "训练循环仍是你写：zero_grad → forward → loss → backward → step",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=11,
    )
    _save(fig, "fig-02-1-numpy-to-torch", theme_name)


def fig_autograd(theme: dict[str, str], theme_name: str) -> None:
    """前向记图、反向结账；.grad 挂在参数上。"""
    fig, ax = _canvas(11.0, 4.6, theme)
    ax.set_xlim(0.0, 11.0)
    ax.set_ylim(0.0, 4.6)
    ax.text(
        5.5,
        4.25,
        "autograd：前向记图，反向按链式法则结账",
        ha="center",
        va="center",
        color=theme["fg"],
        fontsize=15,
        fontweight="bold",
    )

    boxes = [
        ("x\n(4, 2)", 0.2),
        ("Linear\n2 → 2", 2.0),
        ("Sigmoid", 3.8),
        ("Linear\n2 → 1", 5.6),
        ("logits\n(4, 1)", 7.4),
        ("BCEWith\nLogitsLoss", 9.2),
    ]
    for text, x in boxes:
        _box(ax, x, 2.35, 1.55, 0.95, text, theme, fontsize=10.5)

    for i in range(len(boxes) - 1):
        _arrow(
            ax, (boxes[i][1] + 1.58, 2.82), (boxes[i + 1][1] - 0.03, 2.82), theme, color="accent"
        )

    for i in range(len(boxes) - 1, 0, -1):
        _arrow(ax, (boxes[i][1] + 0.02, 2.25), (boxes[i - 1][1] + 1.60, 2.25), theme, color="bad")

    ax.text(1.9, 1.9, "W1.grad", ha="center", va="center", color=theme["bad"], fontsize=10)
    ax.text(5.5, 1.9, "W2.grad", ha="center", va="center", color=theme["bad"], fontsize=10)
    ax.text(
        5.5,
        0.85,
        "backward()：从 loss 往回乘局部导数，梯度写进 .grad",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=11,
    )
    ax.text(
        5.5,
        0.45,
        "requires_grad=True 的参数才记梯度；.grad 默认累加，zero_grad() 清空",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=10,
    )
    _save(fig, "fig-02-2-autograd-graph", theme_name)


def fig_pipeline(theme: dict[str, str], theme_name: str) -> None:
    """300 点如何变成 8 个训练 batch 与 2 个验证 batch。"""
    fig, ax = _canvas(10.4, 4.8, theme)
    ax.set_xlim(0.0, 10.4)
    ax.set_ylim(0.0, 4.8)
    ax.text(
        5.2,
        4.45,
        "Dataset/DataLoader：300 点怎么变成 8 个 batch",
        ha="center",
        va="center",
        color=theme["fg"],
        fontsize=15,
        fontweight="bold",
    )

    _box(ax, 0.2, 2.55, 1.8, 0.95, "两月牙\n300 点", theme)
    _box(ax, 2.4, 2.55, 1.8, 0.95, "分层切分\n240 / 60", theme)
    _box(ax, 4.6, 2.55, 2.1, 0.95, "PointDataset\n__len__ / __getitem__", theme)
    _box(ax, 7.1, 2.55, 2.1, 0.95, "DataLoader\nbatch=32, shuffle", theme)
    _box(ax, 8.2, 1.05, 1.9, 0.9, "训练 8 批\n7×32 + 16", theme, color="accent")
    _box(ax, 5.6, 1.05, 1.9, 0.9, "验证 2 批\n32 + 28", theme, color="muted")

    for x in (2.02, 4.22, 6.72):
        _arrow(ax, (x, 3.02), (x + 0.36, 3.02), theme, color="accent")
    _arrow(ax, (8.15, 2.5), (8.15, 1.98), theme, color="accent")
    _arrow(ax, (7.05, 2.7), (7.5, 1.72), theme, color="muted")

    ax.text(
        5.2,
        0.55,
        "epoch = 训练集完整过一遍 = 8 个 iteration；iteration = 一次参数更新",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=11,
    )
    _save(fig, "fig-02-3-data-pipeline", theme_name)


def fig_loop(theme: dict[str, str], theme_name: str) -> None:
    """五步循环、train/eval 分支、checkpoint。"""
    fig, ax = _canvas(10.6, 5.3, theme)
    ax.set_xlim(0.0, 10.6)
    ax.set_ylim(0.0, 5.3)
    ax.text(
        5.3,
        5.0,
        "训练循环：五步、两种模式、一个 checkpoint",
        ha="center",
        va="center",
        color=theme["fg"],
        fontsize=15,
        fontweight="bold",
    )

    steps = [
        ("zero_grad()", 0.2),
        ("forward", 2.2),
        ("loss", 4.2),
        ("backward()", 6.2),
        ("step()", 8.2),
    ]
    for text, x in steps:
        _box(ax, x, 3.55, 1.7, 0.8, text, theme, color="accent")

    for i in range(len(steps) - 1):
        _arrow(
            ax, (steps[i][1] + 1.73, 3.95), (steps[i + 1][1] - 0.03, 3.95), theme, color="accent"
        )

    _arrow(ax, (9.05, 3.5), (1.05, 3.5), theme, color="muted", rad=0.28)
    ax.text(
        5.2,
        2.75,
        "下一个 batch（或下一个 epoch）",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=10,
    )

    _box(ax, 1.0, 1.45, 3.2, 0.8, "epoch 结束：model.eval()\n+ torch.no_grad()", theme)
    _box(ax, 4.7, 1.45, 2.4, 0.8, "验证 loss / acc", theme, color="muted")
    _box(ax, 7.6, 1.45, 2.0, 0.8, "model.train()\n继续下一轮", theme)
    _arrow(ax, (4.22, 1.85), (4.67, 1.85), theme, color="muted")
    _arrow(ax, (7.12, 1.85), (7.57, 1.85), theme, color="muted")

    ax.text(
        5.3,
        0.55,
        "checkpoint：model / optimizer / epoch / config / seed",
        ha="center",
        va="center",
        color=theme["muted"],
        fontsize=11,
    )
    _save(fig, "fig-02-4-training-loop", theme_name)


def _curve_history() -> list[dict[str, float]]:
    """两月牙实跑 800 epochs；读数写到 artifacts/ch02_curve.csv。"""
    set_seed(7)
    train_loader, val_loader = make_loaders("moons", batch_size=32, seed=7)
    model = MLP(2, 8, 1)
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=1.0)
    history = fit(
        model,
        train_loader,
        val_loader,
        loss_fn,
        optimizer,
        800,
        torch.device("cpu"),
        log_every=0,
    )
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    with (ARTIFACT_DIR / "ch02_curve.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["epoch", "train_loss", "val_loss", "val_acc"])
        writer.writeheader()
        writer.writerows(history)
    return history


def fig_curve(
    theme: dict[str, str],
    theme_name: str,
    history: list[dict[str, float]],
) -> None:
    """两月牙 train/val loss 曲线（实跑）。"""
    epochs = [row["epoch"] for row in history]
    train_loss = [row["train_loss"] for row in history]
    val_loss = [row["val_loss"] for row in history]

    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    ax.set_facecolor(theme["bg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.tick_params(colors=theme["muted"])
    ax.grid(color=theme["grid"], linewidth=0.6, alpha=0.6)

    ax.plot(epochs, train_loss, color=theme["accent"], linewidth=2, label="train loss")
    ax.plot(epochs, val_loss, color=theme["warn"], linewidth=2, label="val loss")
    ax.set_xlabel("epoch", color=theme["fg"])
    ax.set_ylabel("BCE loss", color=theme["fg"])
    ax.set_title("两月牙：train/val loss（实跑）", color=theme["fg"], fontsize=14)
    legend = ax.legend(frameon=False)
    for text in legend.get_texts():
        text.set_color(theme["fg"])

    ax.text(
        0.02,
        0.96,
        f"final train {train_loss[-1]:.4f}  val {val_loss[-1]:.4f}  "
        f"val_acc {history[-1]['val_acc']:.3f}",
        transform=ax.transAxes,
        ha="left",
        va="top",
        color=theme["muted"],
        fontsize=10,
    )
    fig.tight_layout()
    _save(fig, "fig-02-5-train-val-curve", theme_name)


def main() -> None:
    """生成 5 组 light/dark SVG；图 5 需要已安装 torch。"""
    for theme_name, theme in THEMES.items():
        fig_mapping(theme, theme_name)
        fig_autograd(theme, theme_name)
        fig_pipeline(theme, theme_name)
        fig_loop(theme, theme_name)

    history = _curve_history()
    for theme_name, theme in THEMES.items():
        fig_curve(theme, theme_name, history)


if __name__ == "__main__":
    main()
