"""PCA：z-score 后直接做 SVD；不再单独减均值。

z-score 的 (x−μ)/σ 已把列均值变成 0，所以这一步是“相关矩阵 PCA”。
若只减均值不除以标准差，则是协方差 PCA；第 23 章讲过未中心化 SVD，
本章只补这一步。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PCAResult:
    scores: np.ndarray
    loadings: np.ndarray
    explained_variance: np.ndarray
    explained_variance_ratio: np.ndarray
    singular_values: np.ndarray


def pca_via_svd(x_scaled: np.ndarray, n_components: int = 2) -> PCAResult:
    """对 z-score 矩阵做 SVD；返回前 q 个得分、载荷与解释方差。"""
    if n_components < 1:
        raise ValueError("n_components 必须 >= 1")
    u, s, vt = np.linalg.svd(x_scaled, full_matrices=False)
    q = min(n_components, len(s))
    scores = u[:, :q] * s[:q]
    loadings = vt[:q, :]
    variance = s**2 / (len(x_scaled) - 1)
    ratio = variance / variance.sum()
    return PCAResult(
        scores=scores,
        loadings=loadings,
        explained_variance=variance[:q],
        explained_variance_ratio=ratio[:q],
        singular_values=s,
    )


def pca_sklearn(x_scaled: np.ndarray, n_components: int = 2):
    """工具层对照；sklearn 的符号可能与 SVD 相反，比较绝对值。"""
    from sklearn.decomposition import PCA

    model = PCA(n_components=n_components, svd_solver="full", random_state=2032)
    scores = model.fit_transform(x_scaled)
    return model, scores


def reconstruction_error(x_scaled: np.ndarray, n_components: int = 2) -> np.ndarray:
    """L3：每个样本的平方重构误差；用于异常分数的对照。"""
    u, s, vt = np.linalg.svd(x_scaled, full_matrices=False)
    q = min(n_components, len(s))
    recon = (u[:, :q] * s[:q]) @ vt[:q, :]
    diff = x_scaled - recon
    return np.einsum("nd,nd->n", diff, diff)


def top_loadings(loadings: np.ndarray, feature_names: list[str], top: int = 3) -> list[str]:
    """每个主成分绝对值最大的几个原始特征；只用于读方向，不给轴命名。"""
    lines = []
    for i, row in enumerate(loadings):
        order = np.argsort(np.abs(row))[::-1][:top]
        parts = [f"{feature_names[j]} {row[j]:+.2f}" for j in order]
        lines.append(f"PC{i + 1}: " + ", ".join(parts))
    return lines
