"""无监督评估：inertia、轮廓系数、seed/子样本稳定性。

没有标签，所以这里没有 P/R/F1；P/R 只在 anomaly.py 的“构造检查”里出现一次。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, silhouette_score

from kmeans import fit_kmeans


def k_curve(
    x: np.ndarray,
    ks: range = range(2, 9),
    *,
    seed: int = 2032,
    n_init: int = 10,
) -> pd.DataFrame:
    """对每个 k 拟合一次，返回 inertia 与轮廓系数。"""
    rows = []
    for k in ks:
        result = fit_kmeans(x, k, n_init=n_init, seed=seed)
        n_labels = len(np.unique(result.labels))
        sil = silhouette_score(x, result.labels) if n_labels > 1 else float("nan")
        rows.append(
            {
                "k": k,
                "inertia": result.inertia,
                "silhouette": sil,
                "n_iter": result.n_iter,
            }
        )
    return pd.DataFrame(rows)


@dataclass(frozen=True)
class StabilityResult:
    k: int
    mean_ari: float
    min_ari: float
    max_ari: float
    labels_by_seed: dict[int, np.ndarray]


def seed_stability(
    x: np.ndarray,
    k: int,
    *,
    seeds: tuple[int, ...] = (2032, 2033, 2034, 2035, 2036),
    n_init: int = 10,
) -> StabilityResult:
    """同一 k、不同 seed 的聚类一致性；ARI=1 表示划分完全相同。"""
    labels_by_seed = {seed: fit_kmeans(x, k, n_init=n_init, seed=seed).labels for seed in seeds}
    scores = []
    for i, a in enumerate(seeds):
        for b in seeds[i + 1 :]:
            scores.append(adjusted_rand_score(labels_by_seed[a], labels_by_seed[b]))
    arr = np.asarray(scores, dtype=float)
    return StabilityResult(
        k=k,
        mean_ari=float(arr.mean()),
        min_ari=float(arr.min()),
        max_ari=float(arr.max()),
        labels_by_seed=labels_by_seed,
    )


def subsample_stability(
    x: np.ndarray,
    k: int,
    *,
    seed: int = 2032,
    n_boot: int = 10,
    frac: float = 0.8,
    n_init: int = 10,
) -> np.ndarray:
    """在 80% 子样本上拟合，把中心用于全量分配，再与全量划分比 ARI。

    这是“换一批用户，分群还像不像”的教学检查；不是泛化指标。
    """
    rng = np.random.default_rng(seed)
    full = fit_kmeans(x, k, n_init=n_init, seed=seed)
    scores = []
    for _ in range(n_boot):
        idx = rng.choice(len(x), size=int(len(x) * frac), replace=False)
        sub = fit_kmeans(x[idx], k, n_init=n_init, seed=int(rng.integers(1_000_000)))
        # 用子样本中心给全量数据分配，避免两套标签编号不一致。
        d2 = ((x[:, None, :] - sub.centers[None, :, :]) ** 2).sum(axis=2)
        labels_full = d2.argmin(axis=1)
        scores.append(adjusted_rand_score(full.labels, labels_full))
    return np.asarray(scores, dtype=float)
