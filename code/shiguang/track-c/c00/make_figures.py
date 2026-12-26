"""C0 书内图：条件数等高线、log-sum-exp 数值对比（light/dark SVG）。"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

plt.switch_backend("Agg")

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "grid": "#d1d5db",
        "accent": "#2563eb",
        "muted": "#6b7280",
        "warn": "#b45309",
        "ok": "#047857",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "grid": "#374151",
        "accent": "#60a5fa",
        "muted": "#9ca3af",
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


def gd_path(c: float, lr: float, steps: int = 8) -> list[tuple[float, float]]:
    """从 (-1,-1) 出发，L=(a-1)^2 + c(b-2)^2 的 GD 轨迹。"""
    a, b = -1.0, -1.0
    path = [(a, b)]
    for _ in range(steps):
        a = a - lr * 2.0 * (a - 1.0)
        b = b - lr * 2.0 * c * (b - 2.0)
        path.append((a, b))
    return path


def plot_condition(theme_name: str) -> plt.Figure:
    theme = THEMES[theme_name]
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.8), facecolor=theme["bg"])
    panels = [(5.0, 0.1, "κ=5（α=0.1）"), (50.0, 0.012, "κ=50（α=0.012）")]
    a_vals = np.linspace(-1.5, 3.5, 400)
    b_vals = np.linspace(-1.5, 3.5, 400)
    aa, bb = np.meshgrid(a_vals, b_vals)
    for ax, (c, lr, title) in zip(axes, panels):
        _style_axis(ax, theme)
        loss = (aa - 1.0) ** 2 + c * (bb - 2.0) ** 2
        levels = [0.25, 1.0, 2.0, 4.0, 9.0] if c < 10 else [0.25, 1.0, 4.0, 9.0, 16.0]
        ax.contour(aa, bb, loss, levels=levels, colors=theme["grid"], linewidths=1.0)
        path = np.array(gd_path(c, lr))
        ax.plot(path[:, 0], path[:, 1], color=theme["accent"], linewidth=2.0, marker="o", ms=3.5)
        ax.scatter([-1.0], [-1.0], color=theme["warn"], zorder=5, s=28)
        ax.scatter([1.0], [2.0], color=theme["ok"], zorder=5, s=28)
        ax.set_title(title, color=theme["fg"], fontsize=11)
        ax.set_xlabel("a", color=theme["fg"])
        ax.set_ylabel("b", color=theme["fg"])
        ax.set_xlim(-1.5, 3.5)
        ax.set_ylim(-1.5, 3.5)
        ax.grid(color=theme["grid"], linewidth=0.4, alpha=0.5)
    fig.suptitle(
        "条件数越大，等高线越狭长：同在稳定区，慢方向越慢",
        color=theme["fg"],
        fontsize=12,
    )
    fig.tight_layout()
    return fig


def plot_logsumexp(theme_name: str) -> plt.Figure:
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(8.4, 4.0), facecolor=theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.axis("off")
    rows = [
        ("朴素：exp([1000, 1001, 1002])", "float64 溢出 → inf / inf → nan"),
        (
            "稳定：减最大值 z − 1002 = [−2, −1, 0]",
            "exp = [0.1353, 0.3679, 1.0000]，归一化 = [0.0900, 0.2447, 0.6652]",
        ),
        (
            "log-sum-exp = 1002 + ln(1.5032)",
            "= 1002.4076；log-softmax = [−2.4076, −1.4076, −0.4076]",
        ),
    ]
    y = 0.82
    for left, right in rows:
        ax.text(0.04, y, left, fontsize=11, color=theme["fg"], transform=ax.transAxes)
        ax.text(0.04, y - 0.09, right, fontsize=10, color=theme["muted"], transform=ax.transAxes)
        y -= 0.28
    ax.text(
        0.04,
        0.04,
        "softmax(z + c) = softmax(z)：减去最大值不改变结果，只把指数压回 0 附近",
        fontsize=10,
        color=theme["ok"],
        transform=ax.transAxes,
    )
    ax.set_title("同一个 z：[1000, 1001, 1002] 的朴素与稳定实现", color=theme["fg"], fontsize=12)
    fig.tight_layout()
    return fig


def write_all(out_dir: Path) -> list[Path]:
    _setup_fonts()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name in ("light", "dark"):
        fig1 = plot_condition(theme_name)
        path1 = out_dir / f"fig-c0-1-condition-{theme_name}.svg"
        fig1.savefig(path1, format="svg", facecolor=fig1.get_facecolor())
        plt.close(fig1)
        written.append(path1)
        fig2 = plot_logsumexp(theme_name)
        path2 = out_dir / f"fig-c0-2-logsumexp-{theme_name}.svg"
        fig2.savefig(path2, format="svg", facecolor=fig2.get_facecolor())
        plt.close(fig2)
        written.append(path2)
    return written
