"""一页报告：数据/协议/选定 k/画像/异常/边界。

报告明确写“无 test；构造检查 in-sample；top 2% 是复核容量假设”。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from anomaly import (
    distance_to_nearest,
    evaluate_injected,
    flag_top_share,
    top_k_with_truth,
)
from data import FEATURE_COLUMNS, N_INJECTED, N_NORMAL_EXTREME
from evaluate import k_curve, seed_stability, subsample_stability
from features import scaled_matrix
from kmeans import fit_kmeans
from pca import pca_via_svd, top_loadings
from profile import format_profile, profile_with_top

PROTOCOL = """\
- 数据：600 行合成买家 90 天行为表；7 个行为特征；`seed=2032`；不是平台真实行为。
- 无监督：没有人群标签，不做 train/test 划分，不报泛化指标。
- 选 k：inertia + 轮廓系数 + seed/子样本 ARI + 业务可命名/可行动；4 个生成组不是标准答案。
- 异常：到最近质心的距离；top 2% 是复核容量假设，不是“知道异常有多少”。
- 构造检查：12 个注入标签只在最后算一次 P/R，标 in-sample，不用于选 k/定阈值。
"""


def build_report(
    df: pd.DataFrame,
    truth: pd.DataFrame,
    *,
    k: int,
    seed: int = 2032,
    share: float = 0.02,
) -> str:
    """生成 markdown 文本；数值由当前数据与 seed 计算。"""
    x_scaled, _ = scaled_matrix(df)
    result = fit_kmeans(x_scaled, k, seed=seed)
    profile = profile_with_top(df, result.labels)
    curve = k_curve(x_scaled, ks=range(2, 9), seed=seed)
    stability = seed_stability(x_scaled, k, seeds=(seed, seed + 1, seed + 2))
    boot = subsample_stability(x_scaled, k, seed=seed)
    pca = pca_via_svd(x_scaled, n_components=2)
    scores = distance_to_nearest(x_scaled, result.centers)
    flags = flag_top_share(scores, share=share)
    check = evaluate_injected(flags, truth)
    top = top_k_with_truth(df, scores, truth, top=20)

    lines = [
        "# 第 32 章无监督报告（模板输出）",
        "",
        "## 协议",
        "",
        PROTOCOL.strip(),
        "",
        "## 数据",
        "",
        f"- rows: {len(df)}",
        f"- features: {len(FEATURE_COLUMNS)}（{', '.join(FEATURE_COLUMNS)}）",
        f"- injected: {N_INJECTED}；normal extremes: {N_NORMAL_EXTREME}",
        f"- seed: {seed}",
        "",
        "## 选定 k 与稳定性",
        "",
        f"- selected_k: {k}（命令行输入；不是脚本自动选择，理由需在正文写清）",
        f"- inertia: {result.inertia:.3f}",
        f"- mean ARI（seeds）: {stability.mean_ari:.3f}（min {stability.min_ari:.3f}）",
        f"- subsample ARI mean/min: {boot.mean():.3f} / {boot.min():.3f}",
        "",
        "| k | inertia | silhouette |",
        "|---:|---:|---:|",
    ]
    for _, row in curve.iterrows():
        lines.append(f"| {int(row['k'])} | {row['inertia']:.3f} | {row['silhouette']:.3f} |")

    lines += [
        "",
        "## 簇画像",
        "",
        "```text",
        format_profile(profile),
        "```",
        "",
        "## PCA（z-score 后 SVD）",
        "",
        f"- explained variance ratio: {np.round(pca.explained_variance_ratio, 3).tolist()}",
    ]
    lines += ["- " + line for line in top_loadings(pca.loadings, list(FEATURE_COLUMNS))]
    lines += [
        "",
        "## 异常复核清单（in-sample）",
        "",
        f"- flagged: {check.n_flagged}（top {share:.0%} 复核容量假设）",
        f"- injected check: TP={check.tp}, FP={check.fp}, FN={check.fn}, "
        f"precision={check.precision:.3f}, recall={check.recall:.3f}",
        "- 这是构造检查，不是泛化指标；3 个正常极端单列，不算注入异常。",
        "",
        "```text",
        top.to_string(index=False),
        "```",
        "",
        "## 边界",
        "",
        "- 分群不是用户事实；簇名是人为命名，不能用于个人决策。",
        "- 异常≠错误≠欺诈；只交人工复核，不做处置/封号/风控策略。",
        "- 不用于 P1 定价/风控；P1 是挂牌级任务，方法不同。",
        "- 合成教学样本，不代表平台规模；无 PII。",
        "",
    ]
    return "\n".join(lines)


def write_report(text: str, path: str = "exports/REPORT.md") -> Path:
    """显式写盘；默认不写，避免只读环境报错。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target
