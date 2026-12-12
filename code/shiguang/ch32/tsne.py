"""t-SNE：只做可视化，不用于选 k。

t-SNE 保邻域、不保全局距离；簇间距离、簇大小、空洞都不能当结论。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np


def fit_tsne(
    x_scaled: np.ndarray,
    *,
    perplexity: float = 30.0,
    seed: int = 2032,
    max_iter: int = 1000,
    init: str = "pca",
) -> np.ndarray:
    """返回 (n, 2) 的二维坐标；显式设置 perplexity/seed/init。

    `init="pca"` 时随机种子对结果影响很小；要让 seed 对照有意义，
    用 `init="random"`（`tsne_variants` 默认这样做）。
    """
    if not 0 < perplexity < len(x_scaled):
        raise ValueError("perplexity 必须大于 0 且小于样本数")
    from sklearn.manifold import TSNE

    model = TSNE(
        n_components=2,
        perplexity=perplexity,
        random_state=seed,
        init=init,
        learning_rate="auto",
        max_iter=max_iter,
    )
    return model.fit_transform(x_scaled)


def tsne_variants(
    x_scaled: np.ndarray,
    settings: tuple[tuple[float, int], ...] = ((10.0, 2032), (30.0, 2032), (30.0, 2033)),
    *,
    init: str = "random",
) -> dict[str, np.ndarray]:
    """同一批用户、不同 perplexity/seed；用来看哪些团块稳定。"""
    out = {}
    for perplexity, seed in settings:
        key = f"perp{perplexity:g}_seed{seed}"
        out[key] = fit_tsne(x_scaled, perplexity=perplexity, seed=seed, init=init)
    return out


def save_tsne_plot(
    emb: np.ndarray,
    labels: np.ndarray | None,
    path: str | Path,
    *,
    title: str = "t-SNE",
) -> Path:
    """把二维坐标保存成 PNG；没有图形界面也能在 exports/ 下查看。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    if labels is None:
        ax.scatter(emb[:, 0], emb[:, 1], s=14, alpha=0.8, color="#2f6f9f")
    else:
        for j in sorted(np.unique(labels)):
            mask = labels == j
            ax.scatter(emb[mask, 0], emb[mask, 1], s=14, alpha=0.8, label=f"簇 {int(j)}")
        ax.legend(frameon=False, fontsize=8)
    ax.set_title(title)
    ax.set_xlabel("t-SNE 1")
    ax.set_ylabel("t-SNE 2")
    fig.tight_layout()
    fig.savefig(target, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return target
