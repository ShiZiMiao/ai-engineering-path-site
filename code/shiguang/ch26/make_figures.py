"""第 26 章书内图：切线、链式法则、一维 GD、二维等高线、数值导数误差。"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from derivatives import numerical_derivative
from descent import gradient_descent_1d, gradient_descent_2d
from losses import quadratic_1d, quadratic_2d, quadratic_grad_1d, quadratic_grad_2d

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


def plot_tangent(theme_name: str) -> Figure:
    """导数即切线斜率：k=1 负斜率，k=5 正斜率。"""
    theme = THEMES[theme_name]
    k = np.linspace(-0.5, 6.5, 500)
    fig, ax = plt.subplots(figsize=(8.4, 4.8), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.plot(k, quadratic_1d(k), color=theme["accent"], linewidth=2.2, label="f(k)=(k−3)²")
    for point, color, offset in [
        (1.0, theme["warn"], (-0.9, 2.2)),
        (5.0, theme["ok"], (0.8, 1.8)),
    ]:
        slope = quadratic_grad_1d(point)
        tangent_k = np.linspace(point - 1.0, point + 1.0, 100)
        tangent = quadratic_1d(point) + slope * (tangent_k - point)
        ax.plot(tangent_k, tangent, color=color, linestyle="--", linewidth=1.8)
        ax.scatter([point], [quadratic_1d(point)], color=color, zorder=5)
        ax.annotate(
            f"k={point:.0f}\nf'({point:.0f})={slope:+.0f}",
            xy=(point, quadratic_1d(point)),
            xytext=(point + offset[0], quadratic_1d(point) + offset[1]),
            color=theme["fg"],
            fontsize=9,
            arrowprops={"arrowstyle": "->", "color": theme["muted"], "linewidth": 0.9},
        )
    ax.axhline(0, color=theme["grid"], linewidth=0.8)
    ax.set_xlabel("参数 k", color=theme["fg"])
    ax.set_ylabel("损失 f(k)", color=theme["fg"])
    ax.set_title("导数 = 切线斜率：符号告诉你往哪边调", color=theme["fg"], pad=12)
    ax.set_ylim(-4, 12)
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)
    ax.legend(facecolor=theme["bg"], edgecolor=theme["grid"], labelcolor=theme["fg"])
    fig.tight_layout()
    return fig


def plot_chain_rule(theme_name: str) -> Figure:
    """链式法则计算图：x -> z=kx -> e=z-y -> L=e^2。"""
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(9.0, 4.0), facecolor=theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0, 8.4)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    nodes = [
        (0.3, "x"),
        (2.4, "z = kx"),
        (4.5, "e = z − y"),
        (6.6, "L = e²"),
    ]
    width, height, bottom = 1.3, 0.8, 1.8
    for left, label in nodes:
        box = FancyBboxPatch(
            (left, bottom),
            width,
            height,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=theme["box"],
            edgecolor=theme["accent"],
            linewidth=1.4,
        )
        ax.add_patch(box)
        ax.text(
            left + width / 2,
            bottom + height / 2,
            label,
            ha="center",
            va="center",
            color=theme["fg"],
            fontsize=12,
        )

    for left in (0.3 + width, 2.4 + width, 4.5 + width):
        arrow = FancyArrowPatch(
            (left + 0.04, bottom + height / 2),
            (left + 0.76, bottom + height / 2),
            arrowstyle="-|>",
            mutation_scale=13,
            color=theme["muted"],
            linewidth=1.2,
        )
        ax.add_patch(arrow)

    ax.text(2.0, 2.82, "dz/dk = x", ha="center", color=theme["fg"], fontsize=9)
    ax.text(4.1, 2.82, "de/dz = 1", ha="center", color=theme["fg"], fontsize=9)
    ax.text(6.2, 2.82, "dL/de = 2e", ha="center", color=theme["fg"], fontsize=9)
    ax.text(
        4.1,
        0.85,
        "dL/dk = (dL/de) × (de/dz) × (dz/dk) = 2e · x",
        ha="center",
        color=theme["fg"],
        fontsize=12,
    )
    ax.text(
        4.1,
        0.42,
        "对 n 个点取平均：梯度 = mean(2*e_i*x_i)",
        ha="center",
        color=theme["muted"],
        fontsize=9,
    )
    ax.set_title("链式法则：局部敏感度相乘", color=theme["fg"], pad=10)
    fig.tight_layout()
    return fig


def _trace_1d(lr: float, steps: int) -> tuple[list[float], list[float], bool]:
    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        lr,
        quadratic_1d,
        max_iter=steps,
        tol=0.0,
    )
    return [item[0] for item in trace.params], trace.losses, trace.converged


def plot_gd_1d(theme_name: str) -> Figure:
    """一维梯度下降：迭代点与三种学习率的损失曲线。"""
    theme = THEMES[theme_name]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), facecolor=theme["bg"])

    ax = axes[0]
    _style_axis(ax, theme)
    grid_k = np.linspace(-0.5, 6.5, 500)
    ax.plot(grid_k, quadratic_1d(grid_k), color=theme["accent"], linewidth=2.0)
    path_k, path_loss, _ = _trace_1d(0.10, 6)
    ax.plot(path_k, path_loss, color=theme["warn"], marker="o", markersize=5, linewidth=1.4)
    ax.scatter([path_k[0]], [path_loss[0]], color=theme["warn"], s=55, zorder=5)
    ax.annotate(
        "起点 k=0",
        xy=(path_k[0], path_loss[0]),
        xytext=(0.1, 8.6),
        color=theme["fg"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": theme["muted"], "linewidth": 0.9},
    )
    ax.annotate(
        f"6 步后 k≈{path_k[-1]:.2f}",
        xy=(path_k[-1], path_loss[-1]),
        xytext=(3.4, 6.4),
        color=theme["fg"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": theme["muted"], "linewidth": 0.9},
    )
    ax.set_xlabel("参数 k", color=theme["fg"])
    ax.set_ylabel("损失 f(k)", color=theme["fg"])
    ax.set_title("α=0.1：迭代点向 k=3 移动", color=theme["fg"], pad=10)
    ax.set_ylim(-0.5, 10.5)
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)

    ax = axes[1]
    _style_axis(ax, theme)
    for lr, color, label in [
        (0.01, theme["muted"], "α=0.01（慢）"),
        (0.10, theme["accent"], "α=0.1（合适）"),
        (1.10, theme["warn"], "α=1.1（发散）"),
    ]:
        _, losses, _ = _trace_1d(lr, 20)
        ax.semilogy(
            np.arange(len(losses)),
            np.maximum(losses, 1e-16),
            color=color,
            marker="o",
            markersize=3,
            linewidth=1.6,
            label=label,
        )
    ax.set_xlabel("迭代次数", color=theme["fg"])
    ax.set_ylabel("损失（对数轴）", color=theme["fg"])
    ax.set_title("损失曲线：α 太大就发散", color=theme["fg"], pad=10)
    ax.set_ylim(1e-4, 1e5)
    ax.grid(True, which="both", color=theme["grid"], linewidth=0.6, alpha=0.6)
    ax.legend(facecolor=theme["bg"], edgecolor=theme["grid"], labelcolor=theme["fg"])

    fig.tight_layout()
    return fig


def plot_gd_2d(theme_name: str) -> Figure:
    """二维等高线与梯度下降路径；只画两个分量的显式更新。"""
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(7.8, 5.8), facecolor=theme["bg"])
    _style_axis(ax, theme)

    a = np.linspace(-1.5, 3.5, 240)
    b = np.linspace(-1.0, 5.0, 240)
    grid_a, grid_b = np.meshgrid(a, b)
    grid_z = (grid_a - 1.0) ** 2 + 5.0 * (grid_b - 2.0) ** 2
    contour = ax.contour(
        grid_a,
        grid_b,
        grid_z,
        levels=[0.05, 0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0],
        colors=theme["grid"],
        linewidths=0.8,
    )
    ax.clabel(contour, inline=True, fmt="%.1f", fontsize=7, colors=theme["muted"])

    start = np.array([-1.0, -1.0])
    trace = gradient_descent_2d(
        quadratic_grad_2d,
        start,
        0.05,
        quadratic_2d,
        max_iter=30,
        tol=1e-12,
    )
    path = np.array(trace.params)
    ax.plot(path[:, 0], path[:, 1], color=theme["accent"], marker="o", markersize=3, linewidth=1.6)
    ax.scatter([start[0]], [start[1]], color=theme["warn"], s=60, zorder=5, label="起点 (−1,−1)")
    ax.scatter([1.0], [2.0], color=theme["ok"], s=60, zorder=5, label="最小点 (1,2)")

    for point in [(-1.0, -1.0), (0.0, 0.5), (0.5, 1.0)]:
        gradient = quadratic_grad_2d(point)
        norm = float(np.linalg.norm(gradient))
        if norm == 0:
            continue
        direction = -gradient / norm
        ax.arrow(
            point[0],
            point[1],
            0.45 * direction[0],
            0.45 * direction[1],
            head_width=0.07,
            head_length=0.11,
            color=theme["warn"],
            length_includes_head=True,
            linewidth=1.0,
        )
    ax.annotate(
        "负梯度方向",
        xy=(-0.55, -0.35),
        xytext=(-1.35, 0.5),
        color=theme["warn"],
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": theme["warn"], "linewidth": 0.9},
    )
    ax.text(
        1.7,
        3.9,
        "b 方向曲率大，先到 2；\na 方向慢",
        color=theme["fg"],
        fontsize=10,
        bbox={"facecolor": theme["box"], "edgecolor": theme["grid"], "boxstyle": "round,pad=0.3"},
    )
    ax.set_xlabel("参数 a", color=theme["fg"])
    ax.set_ylabel("参数 b", color=theme["fg"])
    ax.set_title("二维等高线与梯度下降路径（α=0.05）", color=theme["fg"], pad=12)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color=theme["grid"], linewidth=0.4, alpha=0.35)
    ax.legend(
        facecolor=theme["bg"],
        edgecolor=theme["grid"],
        labelcolor=theme["fg"],
        loc="lower right",
    )
    fig.tight_layout()
    return fig


def plot_numerical_error(theme_name: str) -> Figure:
    """L3：中心差分的截断误差与浮点误差随步长变化。"""
    theme = THEMES[theme_name]
    hs = np.logspace(-1, -10, 90)
    errors = [abs(numerical_derivative(lambda k: k**3, 1.0, float(h)) - 3.0) for h in hs]
    fig, ax = plt.subplots(figsize=(8.4, 4.8), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.loglog(hs, errors, color=theme["accent"], linewidth=2.0, label="中心差分误差")
    ax.loglog(hs, hs**2, color=theme["warn"], linestyle="--", linewidth=1.2, label="截断误差 ~ h²")
    ax.loglog(
        hs, 1e-16 / hs, color=theme["ok"], linestyle=":", linewidth=1.4, label="浮点误差 ~ ε/h"
    )
    ax.set_xlim(1e-1, 1e-10)
    ax.set_ylim(1e-12, 1e1)
    ax.set_xlabel("步长 h（左大右小，对数轴）", color=theme["fg"])
    ax.set_ylabel("绝对误差", color=theme["fg"])
    ax.set_title("数值导数：步长太大截断，太小浮点", color=theme["fg"], pad=12)
    ax.grid(True, which="both", color=theme["grid"], linewidth=0.6, alpha=0.6)
    ax.legend(facecolor=theme["bg"], edgecolor=theme["grid"], labelcolor=theme["fg"])
    fig.tight_layout()
    return fig


FIGURES: list[tuple[str, Callable[[str], Figure]]] = [
    ("fig-26-1-tangent", plot_tangent),
    ("fig-26-2-chain-rule", plot_chain_rule),
    ("fig-26-3-gd-1d", plot_gd_1d),
    ("fig-26-4-gd-2d", plot_gd_2d),
    ("fig-26-5-numerical-error", plot_numerical_error),
]


def generate_all(exports_dir: Path, book_dir: Path | None = None) -> list[Path]:
    """生成 5 图 × light/dark 的 PNG；book_dir 只写 4 张核心图的 SVG。"""
    _setup_fonts()
    exports_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for name, function in FIGURES:
        core_book = book_dir is not None and name != "fig-26-5-numerical-error"
        for theme_name in ("light", "dark"):
            figure = function(theme_name)
            png_path = exports_dir / f"{name}-{theme_name}.png"
            figure.savefig(
                png_path,
                dpi=200,
                bbox_inches="tight",
                facecolor=figure.get_facecolor(),
            )
            saved.append(png_path)
            if core_book and book_dir is not None:
                book_dir.mkdir(parents=True, exist_ok=True)
                svg_path = book_dir / f"{name}-{theme_name}.svg"
                figure.savefig(
                    svg_path,
                    format="svg",
                    bbox_inches="tight",
                    facecolor=figure.get_facecolor(),
                )
                saved.append(svg_path)
            plt.close(figure)
    return saved
