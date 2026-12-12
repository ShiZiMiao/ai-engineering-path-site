"""第 29 章书内图：混淆矩阵、ROC/PR、CV 切分、阈值-代价。

默认 `--demo` 用 8 行手算小表，写到 `book/assets/images/ch29/`；
`--full` 用 360 行样本的验证集，写到 `exports/ch29/`，不覆盖书内图。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from baseline import expected_cost, rule_score
from data import demo_table, make_dataset
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from metrics import (
    average_precision,
    brier_score,
    precision_recall_curve,
    reliability_curve,
    roc_auc_score,
    roc_curve,
)

plt.switch_backend("Agg")

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
BOOK_OUT = ROOT / "book/assets/images/ch29"
EXPORT_OUT = BASE_DIR / "exports/ch29"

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


def _style_axis(ax: Axes, theme: dict[str, str]) -> None:
    ax.set_facecolor(theme["bg"])
    ax.tick_params(colors=theme["fg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.grid(True, color=theme["grid"], linewidth=0.6, alpha=0.5)


def _save(fig: Figure, name: str, theme_name: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}-{theme_name}.svg"
    fig.savefig(path, format="svg", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def plot_confusion(theme_name: str, theme: dict[str, str], out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    ax.set_facecolor(theme["bg"])
    ax.set_xlim(0, 2)
    ax.set_ylim(0, 2)
    ax.axis("off")

    cells = [
        (0, 1, "TP\n命中", theme["ok"]),
        (1, 1, "FP\n误报", theme["bad"]),
        (0, 0, "FN\n漏报", theme["warn"]),
        (1, 0, "TN\n正确排除", theme["accent"]),
    ]
    for x, y, label, color in cells:
        ax.add_patch(
            Rectangle(
                (x + 0.04, y + 0.04),
                0.92,
                0.92,
                facecolor=theme["box"],
                edgecolor=color,
                linewidth=2.2,
            )
        )
        ax.text(
            x + 0.5,
            y + 0.5,
            label,
            ha="center",
            va="center",
            color=theme["fg"],
            fontsize=16,
            linespacing=1.5,
        )

    ax.text(0.5, 1.98, "实际正", ha="center", va="bottom", color=theme["fg"], fontsize=12)
    ax.text(1.5, 1.98, "实际负", ha="center", va="bottom", color=theme["fg"], fontsize=12)
    ax.text(
        -0.06, 1.5, "预测正", ha="right", va="center", rotation=90, color=theme["fg"], fontsize=12
    )
    ax.text(
        -0.06, 0.5, "预测负", ha="right", va="center", rotation=90, color=theme["fg"], fontsize=12
    )
    ax.text(
        1.0,
        -0.12,
        "四格计数看数据；P/R/F1 由四格派生。数值 2×2 见表 29.1。",
        ha="center",
        va="top",
        color=theme["muted"],
        fontsize=10,
        clip_on=False,
    )
    return _save(fig, "fig-29-1-confusion-matrix", theme_name, out_dir)


def plot_roc_pr(
    theme_name: str, theme: dict[str, str], out_dir: Path, y: np.ndarray, scores: np.ndarray
) -> Path:
    fpr, tpr, _ = roc_curve(y, scores)
    precision_values, recall_values, _ = precision_recall_curve(y, scores)
    # 补 (0,1) 起点：第一个阈值之前没有正例，Precision 记为 1。
    pr_recall = np.r_[0.0, recall_values]
    pr_precision = np.r_[1.0, precision_values]
    auroc = roc_auc_score(y, scores)
    ap = average_precision(y, scores)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    for ax in axes:
        _style_axis(ax, theme)

    axes[0].plot(fpr, tpr, color=theme["accent"], linewidth=2.2, marker="o", markersize=3)
    axes[0].plot([0, 1], [0, 1], color=theme["muted"], linestyle="--", linewidth=1.2)
    axes[0].set_xlim(-0.02, 1.02)
    axes[0].set_ylim(-0.02, 1.02)
    axes[0].set_xlabel("FPR（误报率）", color=theme["fg"])
    axes[0].set_ylabel("TPR（召回率）", color=theme["fg"])
    axes[0].set_title(f"ROC 曲线：AUC = {auroc:.3f}", color=theme["fg"])

    axes[1].step(
        pr_recall,
        pr_precision,
        where="post",
        color=theme["accent"],
        linewidth=2.2,
    )
    axes[1].fill_between(pr_recall, pr_precision, step="post", color=theme["accent"], alpha=0.12)
    axes[1].set_xlim(-0.02, 1.02)
    axes[1].set_ylim(-0.02, 1.02)
    axes[1].set_xlabel("Recall（召回率）", color=theme["fg"])
    axes[1].set_ylabel("Precision（精确率）", color=theme["fg"])
    axes[1].set_title(f"PR 曲线：AP ≈ {ap:.3f}", color=theme["fg"])

    fig.text(
        0.5,
        -0.02,
        "8 行小表示意；完整样本运行 `python main.py roc`。",
        ha="center",
        color=theme["muted"],
        fontsize=10,
    )
    return _save(fig, "fig-29-2-roc-pr", theme_name, out_dir)


def plot_cv(theme_name: str, theme: dict[str, str], out_dir: Path) -> Path:
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 6.2))
    fig.patch.set_facecolor(theme["bg"])
    for ax in axes:
        ax.set_facecolor(theme["bg"])
        ax.set_xlim(0, 10.4)
        ax.set_ylim(0, 5.8)
        ax.axis("off")

    # 上半：5 折
    for row in range(5):
        y = 4.6 - row
        for block in range(5):
            x = 1.2 + block * 1.7
            color = theme["warn"] if block == row else theme["accent"]
            ax = axes[0]
            ax.add_patch(
                Rectangle(
                    (x, y),
                    1.5,
                    0.55,
                    facecolor=color,
                    alpha=0.85,
                    edgecolor=theme["bg"],
                    linewidth=1.2,
                )
            )
            ax.text(
                x + 0.75,
                y + 0.275,
                "验证" if block == row else "训练",
                ha="center",
                va="center",
                color=theme["bg"],
                fontsize=8,
            )
        axes[0].text(
            0.35,
            y + 0.275,
            f"第{row + 1}折",
            ha="right",
            va="center",
            color=theme["fg"],
            fontsize=9,
        )
    axes[0].set_title("K 折：随机打乱，每折轮流做验证", color=theme["fg"], fontsize=12)

    # 下半：时间序列
    for row in range(5):
        y = 4.6 - row
        ax = axes[1]
        train_width = 1.0 + row * 1.2
        ax.add_patch(
            Rectangle(
                (1.2, y),
                train_width,
                0.55,
                facecolor=theme["accent"],
                alpha=0.85,
                edgecolor=theme["bg"],
                linewidth=1.2,
            )
        )
        ax.add_patch(
            Rectangle(
                (1.2 + train_width, y),
                1.2,
                0.55,
                facecolor=theme["warn"],
                alpha=0.85,
                edgecolor=theme["bg"],
                linewidth=1.2,
            )
        )
        ax.add_patch(
            Rectangle(
                (1.2 + train_width + 1.2, y),
                9.2 - (1.2 + train_width + 1.2),
                0.55,
                facecolor=theme["grid"],
                alpha=0.35,
                edgecolor=theme["bg"],
                linewidth=1.2,
            )
        )
        ax.text(
            0.35, y + 0.275, f"切{row + 1}", ha="right", va="center", color=theme["fg"], fontsize=9
        )
    axes[1].text(2.0, 0.35, "训练（过去）", color=theme["fg"], fontsize=9)
    axes[1].text(7.2, 0.35, "未使用", color=theme["muted"], fontsize=9)
    axes[1].set_title("时间序列：训练在前、验证在后，不能打乱", color=theme["fg"], fontsize=12)

    fig.text(
        0.5,
        0.01,
        "示意图；实际切分由 `cv.py` 生成。",
        ha="center",
        color=theme["muted"],
        fontsize=10,
    )
    return _save(fig, "fig-29-3-cv-splits", theme_name, out_dir)


def plot_threshold_cost(
    theme_name: str, theme: dict[str, str], out_dir: Path, y: np.ndarray, scores: np.ndarray
) -> Path:
    thresholds = np.unique(scores)
    thresholds = np.r_[thresholds, thresholds.max() + 1e-9]
    cost_fn10 = [expected_cost(y, (scores >= t).astype(int), 10.0, 1.0) for t in thresholds]
    cost_fp10 = [expected_cost(y, (scores >= t).astype(int), 1.0, 10.0) for t in thresholds]
    f1_values = []
    for t in thresholds:
        pred = (scores >= t).astype(int)
        tp = int(np.sum((y == 1) & (pred == 1)))
        fp = int(np.sum((y == 0) & (pred == 1)))
        fn = int(np.sum((y == 1) & (pred == 0)))
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1_values.append(2 * p * r / (p + r) if (p + r) else 0.0)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6))
    fig.patch.set_facecolor(theme["bg"])
    for ax in axes:
        _style_axis(ax, theme)

    axes[0].plot(
        thresholds, cost_fn10, color=theme["accent"], marker="o", linewidth=2.0, label="FN=10, FP=1"
    )
    axes[0].plot(
        thresholds, cost_fp10, color=theme["warn"], marker="s", linewidth=2.0, label="FN=1, FP=10"
    )
    best_fn10 = int(np.argmin(cost_fn10))
    best_fp10 = int(np.argmin(cost_fp10))
    axes[0].scatter(
        [thresholds[best_fn10]], [cost_fn10[best_fn10]], color=theme["ok"], s=70, zorder=5
    )
    axes[0].scatter(
        [thresholds[best_fp10]], [cost_fp10[best_fp10]], color=theme["bad"], s=70, zorder=5
    )
    axes[0].set_xlabel("阈值", color=theme["fg"])
    axes[0].set_ylabel("单样本期望代价", color=theme["fg"])
    axes[0].set_title("代价曲线：成本比改变，最优阈值移动", color=theme["fg"])
    axes[0].legend(facecolor=theme["box"], edgecolor=theme["grid"], labelcolor=theme["fg"])

    axes[1].plot(thresholds, f1_values, color=theme["ok"], marker="o", linewidth=2.0)
    best_f1 = int(np.argmax(f1_values))
    axes[1].scatter(
        [thresholds[best_f1]], [f1_values[best_f1]], color=theme["warn"], s=70, zorder=5
    )
    axes[1].set_xlabel("阈值", color=theme["fg"])
    axes[1].set_ylabel("F1", color=theme["fg"])
    axes[1].set_ylim(-0.02, 1.02)
    axes[1].set_title("F1 最大处 ≠ 所有代价下的最优阈值", color=theme["fg"])

    fig.text(
        0.5,
        -0.02,
        "8 行小表示意；代价是教学假设，不是平台规则。",
        ha="center",
        color=theme["muted"],
        fontsize=10,
    )
    return _save(fig, "fig-29-4-threshold-cost", theme_name, out_dir)


def plot_calibration(
    theme_name: str, theme: dict[str, str], out_dir: Path, y: np.ndarray, scores: np.ndarray
) -> Path:
    center = float(np.median(scores))
    scale = float(np.std(scores)) or 1.0
    probs = 1.0 / (1.0 + np.exp(-(scores - center) / scale))
    curve = reliability_curve(y, probs, n_bins=5)
    brier = brier_score(y, probs)
    mean_pred = [row[0] for row in curve]
    observed = [row[1] for row in curve]
    counts = [row[2] for row in curve]
    max_count = max(counts) if counts else 1
    sizes = [30 + 50 * count / max_count for count in counts]

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    fig.patch.set_facecolor(theme["bg"])
    _style_axis(ax, theme)
    ax.plot([0, 1], [0, 1], color=theme["muted"], linestyle="--", linewidth=1.2)
    ax.scatter(
        mean_pred,
        observed,
        s=sizes,
        color=theme["accent"],
        edgecolor=theme["bg"],
        linewidth=1.2,
        zorder=5,
    )
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel("平均预测概率", color=theme["fg"])
    ax.set_ylabel("实际正例率", color=theme["fg"])
    ax.set_title(f"可靠性图：Brier = {brier:.3f}", color=theme["fg"])
    fig.text(
        0.5,
        -0.02,
        "构造伪概率，不是平台概率；点大小=箱内样本数。",
        ha="center",
        color=theme["muted"],
        fontsize=10,
    )
    return _save(fig, "fig-29-5-calibration", theme_name, out_dir)


def _demo_arrays() -> tuple[np.ndarray, np.ndarray]:
    demo = demo_table()
    return demo["y"].to_numpy(dtype=int), demo["score"].to_numpy(dtype=float)


def _full_arrays() -> tuple[np.ndarray, np.ndarray]:
    df = make_dataset().sort_values("listed_at").reset_index(drop=True)
    n_train = int(round(len(df) * 0.6))
    n_val = int(round(len(df) * 0.2))
    val = df.iloc[n_train : n_train + n_val].copy()
    y = val["is_deep_discount"].to_numpy(dtype=int)
    scores = rule_score(val)
    return y, scores


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="用 360 行样本，写到 exports/ch29")
    parser.add_argument("--demo", action="store_true", help="用 8 行小表，写书内图（默认）")
    args = parser.parse_args()
    if args.full and args.demo:
        parser.error("--demo 与 --full 只能选一个")
    out_dir = EXPORT_OUT if args.full else BOOK_OUT
    y, scores = _full_arrays() if args.full else _demo_arrays()

    for theme_name, theme in THEMES.items():
        plot_confusion(theme_name, theme, out_dir)
        plot_roc_pr(theme_name, theme, out_dir, y, scores)
        plot_cv(theme_name, theme, out_dir)
        plot_threshold_cost(theme_name, theme, out_dir, y, scores)
        plot_calibration(theme_name, theme, EXPORT_OUT, y, scores)
    print(f"figures: {out_dir}")
    print(f"calibration: {EXPORT_OUT}")


if __name__ == "__main__":
    main()
