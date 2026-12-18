"""第 6 章书内图生成器：卷积滑动、CNN 形状流、数据增强示例。

运行 `python make_figures.py` 会把三组 light/dark SVG 写到
`book/assets/images/chl06/`。图 6.4 是正文 Mermaid，不在此脚本。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
from augment import random_brightness, random_crop_translate, random_flip
from data import make_image
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

plt.switch_backend("Agg")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl06"

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "muted": "#6b7280",
        "grid": "#d1d5db",
        "accent": "#2563eb",
        "accent2": "#7c3aed",
        "box": "#eff6ff",
        "box2": "#f5f3ff",
        "warn": "#b45309",
        "line": "#94a3b8",
        "img_bg": "#f8fafc",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "muted": "#9ca3af",
        "grid": "#374151",
        "accent": "#60a5fa",
        "accent2": "#a78bfa",
        "box": "#1f2937",
        "box2": "#2e1065",
        "warn": "#fbbf24",
        "line": "#64748b",
        "img_bg": "#0b1220",
    },
}


def _save(fig: plt.Figure, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.svg", format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)


def _arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="->",
            mutation_scale=12,
            linewidth=1.4,
            color=color,
        )
    )


def fig_conv_sliding(theme: str) -> None:
    """图 6.1：同一 3×3 核在 7×7 输入上滑动，输出 5×5 特征图。"""
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(8.8, 4.0), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    def draw_grid(x0: float, y0: float, size: int, cell: float, highlight: tuple[int, int] | None):
        for row in range(size):
            for col in range(size):
                color = c["box"]
                if (
                    highlight
                    and highlight[0] <= row < highlight[0] + 3
                    and highlight[1] <= col < highlight[1] + 3
                ):
                    color = c["accent2"]
                ax.add_patch(
                    Rectangle(
                        (x0 + col * cell, y0 + (size - 1 - row) * cell),
                        cell,
                        cell,
                        facecolor=color,
                        edgecolor=c["grid"],
                        linewidth=0.7,
                    )
                )

    draw_grid(0.4, 1.0, 7, 0.55, (2, 1))
    ax.text(0.4, 5.2, "输入 7×7", color=c["fg"], fontsize=10)
    ax.text(0.4, 0.45, "3×3 窗口（同一组权重）", color=c["accent2"], fontsize=8)

    draw_grid(5.0, 1.75, 5, 0.55, (0, 0))
    ax.text(5.0, 5.2, "特征图 5×5", color=c["fg"], fontsize=10)
    ax.text(5.0, 0.45, "每个位置复用同一个核", color=c["accent"], fontsize=8)

    _arrow(ax, (4.45, 3.1), (4.9, 3.1), c["accent"])
    ax.text(4.43, 3.35, "滑动", color=c["accent"], fontsize=8, ha="right")
    ax.text(
        0.4,
        0.15,
        "卷积核在图上逐块做点积；权重共享让参数量与图像大小无关",
        color=c["muted"],
        fontsize=8,
    )
    _save(fig, f"fig-06-1-conv-sliding-{theme}")


def fig_shape_flow(theme: str) -> None:
    """图 6.2：输入到分类头的形状流，标参数与感受野。"""
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(10.8, 3.6), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 4.4)
    ax.axis("off")

    boxes = [
        ("输入\n(3,32,32)", 0.2, 2.7, 1.7, 1.0, c["box"]),
        ("Conv 3×3, 8\n(8,32,32)\n224", 2.2, 2.7, 1.9, 1.0, c["box"]),
        ("Pool 2×2\n(8,16,16)\n0", 4.4, 2.7, 1.7, 1.0, c["box2"]),
        ("Conv 3×3, 16\n(16,16,16)\n1168", 6.4, 2.7, 1.9, 1.0, c["box"]),
        ("Pool 2×2\n(16,8,8)\n0", 8.6, 2.7, 1.7, 1.0, c["box2"]),
        ("Conv 3×3, 32\n(32,8,8)\n4640", 10.5, 2.7, 1.9, 1.0, c["box"]),
        ("GAP\n(32,1,1)\n0", 4.4, 0.8, 1.7, 1.0, c["box2"]),
        ("Flatten\n(32)\n0", 6.4, 0.8, 1.7, 1.0, c["box2"]),
        ("Linear\n(3)\n99", 8.35, 0.8, 1.7, 1.0, c["box"]),
    ]
    for text, x, y, width, height, color in boxes:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                width,
                height,
                boxstyle="round,pad=0.03,rounding_size=0.08",
                facecolor=color,
                edgecolor=c["line"],
                linewidth=1.0,
            )
        )
        ax.text(
            x + width / 2,
            y + height / 2,
            text,
            ha="center",
            va="center",
            color=c["fg"],
            fontsize=7.6,
        )

    for x in (1.95, 4.15, 6.15, 8.35, 10.25):
        _arrow(ax, (x, 3.2), (x + 0.2, 3.2), c["accent"])
    _arrow(ax, (11.45, 2.65), (5.25, 1.85), c["accent"])
    _arrow(ax, (6.15, 1.3), (6.35, 1.3), c["accent"])
    _arrow(ax, (8.15, 1.3), (8.3, 1.3), c["accent"])

    ax.text(
        0.2,
        0.2,
        "参数量合计 6243；感受野 3→4→8→10→18，GAP 覆盖整图（按输入截断为 32）",
        color=c["muted"],
        fontsize=8,
    )
    _save(fig, f"fig-06-2-cnn-shape-flow-{theme}")


def fig_augmentation(theme: str) -> None:
    """图 6.3：同一张合成图的 original/flip/crop/brightness 四种输入。

    不画增强强度柱状图：三档差异在 seed 波动内，没有清晰方向；
    读数交给表 6.3，避免图给出错误方向。
    """
    c = THEMES[theme]
    rng = np.random.default_rng(11)
    image = torch.from_numpy(make_image(0, rng)).permute(2, 0, 1)
    generator = torch.Generator().manual_seed(12)
    variants = [
        ("原图", image),
        ("翻转", random_flip(image, p=1.0, generator=generator)),
        ("裁剪/平移", random_crop_translate(image, 3, generator)),
        ("亮度", random_brightness(image, 0.45, generator)),
    ]

    fig, axes = plt.subplots(1, 4, figsize=(9.4, 2.8), dpi=120)
    fig.set_facecolor(c["bg"])
    for ax, (title, tensor) in zip(axes, variants, strict=True):
        ax.imshow(tensor.permute(1, 2, 0).numpy(), interpolation="nearest")
        ax.set_title(title, color=c["fg"], fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_facecolor(c["bg"])
    fig.suptitle("数据增强：同一张合成图的四种输入", color=c["fg"], fontsize=10)
    fig.text(
        0.01,
        0.01,
        "构造的合成商品图，不是真实商品照片；三档增强差异在 seed 波动内，读数见表 6.3",
        color=c["muted"],
        fontsize=8,
    )
    _save(fig, f"fig-06-3-augmentation-{theme}")


def main() -> None:
    for theme in ("light", "dark"):
        fig_conv_sliding(theme)
        fig_shape_flow(theme)
        fig_augmentation(theme)
    print(f"wrote 6 SVG files to {OUT_DIR}")


if __name__ == "__main__":
    main()
