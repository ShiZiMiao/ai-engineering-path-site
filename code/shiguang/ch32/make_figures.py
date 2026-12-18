"""生成第 32 章的 4 组 light/dark SVG。

运行：`python make_figures.py`（在本目录）。图是教学示意；数值随 seed/环境
有末位差异，正文以 `main.py` 输出为准。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from data import generate_users
from evaluate import k_curve
from features import raw_matrix, scaled_matrix
from kmeans import fit_kmeans
from pca import pca_via_svd
from tsne import fit_tsne

matplotlib.use("Agg", force=True)

OUT = Path(__file__).resolve().parents[3] / "book" / "assets" / "images" / "ch32"
K = 4
SEED = 2032

LIGHT = {
    "bg": "#ffffff",
    "fg": "#1f2937",
    "grid": "#d1d5db",
    "colors": ["#2f6f9f", "#c46a3a", "#4f8a5b", "#8a5fa8", "#b08a2e"],
}
DARK = {
    "bg": "#111827",
    "fg": "#e5e7eb",
    "grid": "#374151",
    "colors": ["#7fb3d5", "#e8a87c", "#8fc9a0", "#c7a3e0", "#d8c07a"],
}


def _style(ax, theme: dict, title: str, xlabel: str, ylabel: str) -> None:
    ax.set_facecolor(theme["bg"])
    ax.set_title(title, color=theme["fg"], fontsize=11)
    ax.set_xlabel(xlabel, color=theme["fg"], fontsize=9)
    ax.set_ylabel(ylabel, color=theme["fg"], fontsize=9)
    ax.tick_params(colors=theme["fg"], labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.grid(color=theme["grid"], linewidth=0.5, alpha=0.5)


def _scatter(ax, x, y, labels, theme: dict) -> None:
    for j in sorted(np.unique(labels)):
        mask = labels == j
        ax.scatter(
            x[mask],
            y[mask],
            s=14,
            alpha=0.8,
            color=theme["colors"][int(j) % len(theme["colors"])],
            edgecolors="none",
            label=f"簇 {int(j)}",
        )


def _save(fig, name: str, theme: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.patch.set_facecolor(theme["bg"])
    fig.savefig(OUT / name, format="svg", facecolor=theme["bg"], bbox_inches="tight")
    plt.close(fig)


def figure_raw_vs_scaled(df, theme: dict, suffix: str) -> None:
    x_raw = raw_matrix(df)
    x_scaled, _ = scaled_matrix(df)
    raw_labels = fit_kmeans(x_raw, K, seed=SEED).labels
    scaled_labels = fit_kmeans(x_scaled, K, seed=SEED).labels

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    _scatter(
        axes[0],
        df["orders_90d"].to_numpy(),
        df["gmv_90d"].to_numpy(),
        raw_labels,
        theme,
    )
    _style(axes[0], theme, "不标准化：GMV 量纲主导", "orders_90d（单）", "gmv_90d（元）")
    _scatter(axes[1], x_scaled[:, 0], x_scaled[:, 1], scaled_labels, theme)
    _style(axes[1], theme, "z-score 后：各特征同等权重", "orders_90d（z）", "gmv_90d（z）")
    axes[0].legend(frameon=False, fontsize=7, labelcolor=theme["fg"], loc="upper left")
    _save(fig, f"fig-32-1-raw-vs-scaled-{suffix}.svg", theme)


def figure_k_selection(theme: dict, suffix: str) -> None:
    df, _truth = generate_users()
    x_scaled, _ = scaled_matrix(df)
    curve = k_curve(x_scaled, ks=range(2, 9), seed=SEED)

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    axes[0].plot(curve["k"], curve["inertia"], marker="o", color=theme["colors"][0])
    _style(axes[0], theme, "inertia 随 k 单调下降", "k", "inertia")
    axes[1].plot(curve["k"], curve["silhouette"], marker="o", color=theme["colors"][1])
    _style(axes[1], theme, "轮廓系数有峰值", "k", "silhouette")
    best = curve.loc[curve["silhouette"].idxmax(), "k"]
    axes[1].axvline(best, color=theme["colors"][2], linestyle="--", linewidth=1)
    axes[1].annotate(
        f"最高点 k={int(best)}",
        xy=(best, curve["silhouette"].max()),
        xytext=(best + 0.3, curve["silhouette"].max()),
        color=theme["fg"],
        fontsize=8,
    )
    _save(fig, f"fig-32-2-k-selection-{suffix}.svg", theme)


def figure_pca(theme: dict, suffix: str) -> None:
    df, _truth = generate_users()
    x_scaled, _ = scaled_matrix(df)
    labels = fit_kmeans(x_scaled, K, seed=SEED).labels
    result = pca_via_svd(x_scaled, n_components=2)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    _scatter(axes[0], result.scores[:, 0], result.scores[:, 1], labels, theme)
    _style(axes[0], theme, "PCA：前两个主成分", "PC1", "PC2")
    axes[0].legend(frameon=False, fontsize=7, labelcolor=theme["fg"], loc="best")

    ratio = result.explained_variance_ratio
    axes[1].bar(["PC1", "PC2"], ratio, color=[theme["colors"][0], theme["colors"][1]])
    _style(axes[1], theme, "解释方差比", "主成分", "ratio")
    for i, v in enumerate(ratio):
        axes[1].text(i, v, f"{v:.1%}", ha="center", va="bottom", color=theme["fg"], fontsize=9)
    _save(fig, f"fig-32-3-pca-{suffix}.svg", theme)


def figure_tsne(theme: dict, suffix: str) -> None:
    df, _truth = generate_users()
    x_scaled, _ = scaled_matrix(df)
    labels = fit_kmeans(x_scaled, K, seed=SEED).labels
    emb = fit_tsne(x_scaled, perplexity=30.0, seed=SEED)

    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    _scatter(ax, emb[:, 0], emb[:, 1], labels, theme)
    _style(ax, theme, "t-SNE（perplexity=30，seed=2032）", "t-SNE 1", "t-SNE 2")
    ax.legend(frameon=False, fontsize=7, labelcolor=theme["fg"], loc="best")
    _save(fig, f"fig-32-4-tsne-{suffix}.svg", theme)


def main() -> None:
    df, _truth = generate_users()
    for theme, suffix in ((LIGHT, "light"), (DARK, "dark")):
        figure_raw_vs_scaled(df, theme, suffix)
        figure_k_selection(theme, suffix)
        figure_pca(theme, suffix)
        figure_tsne(theme, suffix)
    print(f"figures written to {OUT}")


if __name__ == "__main__":
    main()
