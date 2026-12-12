"""第 23 章书内数据图：相似度热力图、能量分布、二维投影。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from features import build_feature_matrix, load_products
from svd_demo import energy_share, project_2d, svd_components
from vectors import cosine_matrix

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "grid": "#d1d5db",
        "accent": "#2563eb",
        "muted": "#6b7280",
    },
    "dark": {
        "bg": "#111827",
        "fg": "#f9fafb",
        "grid": "#374151",
        "accent": "#60a5fa",
        "muted": "#9ca3af",
    },
}

CATEGORY_COLORS = {
    "数码": "#2563eb",
    "图书": "#7c3aed",
    "生活用品": "#059669",
    "家具": "#d97706",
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


def _style_axis(ax, theme: dict[str, str]) -> None:
    ax.set_facecolor(theme["bg"])
    ax.tick_params(colors=theme["fg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])


def plot_similarity_heatmap(
    matrix: np.ndarray,
    item_ids: list[str],
    theme_name: str,
):
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(7.2, 6.0), facecolor=theme["bg"])
    image = ax.imshow(matrix, cmap="viridis", vmin=0.0, vmax=1.0)
    ax.set_xticks(range(len(item_ids)))
    ax.set_yticks(range(len(item_ids)))
    ax.set_xticklabels(item_ids, rotation=45, ha="right", color=theme["fg"])
    ax.set_yticklabels(item_ids, color=theme["fg"])
    query = item_ids.index("SP003")
    ax.get_xticklabels()[query].set_color(theme["accent"])
    ax.get_yticklabels()[query].set_color(theme["accent"])
    ax.get_xticklabels()[query].set_fontweight("bold")
    ax.get_yticklabels()[query].set_fontweight("bold")
    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):
            value = float(matrix[row, col])
            color = "white" if value < 0.55 else "black"
            ax.text(
                col,
                row,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=7.5,
                color=color,
            )
    ax.set_title("8 个商品的余弦相似度（缩放后）", color=theme["fg"], pad=12)
    colorbar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    colorbar.set_label("余弦相似度", color=theme["fg"])
    colorbar.ax.tick_params(colors=theme["fg"])
    colorbar.outline.set_edgecolor(theme["grid"])
    fig.tight_layout()
    return fig


def plot_energy(singular_values: np.ndarray, theme_name: str):
    theme = THEMES[theme_name]
    share = energy_share(singular_values)
    labels = ["方向 1", "方向 2", "其余 4 个方向"]
    values = [float(share[0]), float(share[1]), float(1.0 - share[0] - share[1])]
    colors = [theme["accent"], "#38bdf8", theme["muted"]]

    fig, ax = plt.subplots(figsize=(7.2, 4.2), facecolor=theme["bg"])
    _style_axis(ax, theme)
    bars = ax.bar(labels, values, color=colors, width=0.6)
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.02,
            f"{value:.0%}",
            ha="center",
            va="bottom",
            color=theme["fg"],
            fontsize=11,
        )
    ax.set_ylim(0.0, 1.0)
    ax.set_ylabel("能量占比", color=theme["fg"])
    ax.set_title("8×6 矩阵：前两个方向保留大部分能量", color=theme["fg"], pad=12)
    ax.grid(axis="y", color=theme["grid"], linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    return fig


def plot_projection(
    coordinates: np.ndarray,
    item_ids: list[str],
    categories: list[str],
    theme_name: str,
):
    theme = THEMES[theme_name]
    fig, ax = plt.subplots(figsize=(7.0, 6.0), facecolor=theme["bg"])
    _style_axis(ax, theme)
    ax.axhline(0.0, color=theme["grid"], linewidth=0.8, zorder=0)
    ax.axvline(0.0, color=theme["grid"], linewidth=0.8, zorder=0)

    for index, (item_id, category) in enumerate(zip(item_ids, categories)):
        x_value, y_value = float(coordinates[index, 0]), float(coordinates[index, 1])
        color = CATEGORY_COLORS[category]
        if item_id == "SP003":
            ax.scatter(x_value, y_value, marker="*", s=220, color=color, zorder=3)
        elif item_id == "SP007":
            ax.scatter(
                x_value,
                y_value,
                marker="s",
                s=70,
                facecolors="none",
                edgecolors=color,
                linewidths=1.8,
                zorder=3,
            )
        else:
            ax.scatter(x_value, y_value, marker="o", s=70, color=color, zorder=3)
        ax.annotate(
            item_id,
            (x_value, y_value),
            textcoords="offset points",
            xytext=(6, 5),
            fontsize=8,
            color=theme["fg"],
        )

    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=color, markersize=8)
        for color in CATEGORY_COLORS.values()
    ]
    ax.legend(
        handles,
        list(CATEGORY_COLORS.keys()),
        frameon=False,
        labelcolor=theme["fg"],
        loc="best",
    )
    ax.set_xlabel("方向 1", color=theme["fg"])
    ax.set_ylabel("方向 2", color=theme["fg"])
    ax.set_title("8 个商品的二维投影（线性投影）", color=theme["fg"], pad=12)
    ax.grid(color=theme["grid"], linewidth=0.5, alpha=0.6)
    fig.tight_layout()
    return fig


def _save_figure(
    figure,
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
        suffix = "" if theme_name == "light" else "-dark"
        svg_path = book_dir / f"{book_name}{suffix}.svg"
        figure.savefig(svg_path, format="svg", bbox_inches="tight", facecolor=background)
        paths.append(svg_path)
    return paths


def generate_all(out_dir: Path, book_dir: Path | None = None) -> list[Path]:
    """生成 3 张数据图 × light/dark；可选写出书内同名 SVG。"""
    _setup_fonts()
    rows = load_products()
    features, item_ids, _ = build_feature_matrix(rows)
    categories = [row["category"] for row in rows]
    matrix = cosine_matrix(features)
    _, singular_values, vt = svd_components(features)
    coordinates = project_2d(features, vt)
    if book_dir is not None:
        book_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for theme_name in THEMES:
        heatmap = plot_similarity_heatmap(matrix, item_ids, theme_name)
        paths.extend(
            _save_figure(
                heatmap,
                out_dir,
                f"fig-23-3-similarity-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-23-3-similarity-heatmap",
            )
        )
        plt.close(heatmap)

        energy = plot_energy(singular_values, theme_name)
        paths.extend(
            _save_figure(
                energy,
                out_dir,
                f"fig-23-4-energy-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-23-4-energy",
            )
        )
        plt.close(energy)

        projection = plot_projection(coordinates, item_ids, categories, theme_name)
        paths.extend(
            _save_figure(
                projection,
                out_dir,
                f"fig-23-5-projection-{theme_name}.png",
                theme_name,
                book_dir,
                "fig-23-5-projection",
            )
        )
        plt.close(projection)
    return paths
