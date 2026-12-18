"""第 5 章书内图生成器：泛化差距、归一化统计轴、调度与裁剪。

运行 `python make_figures.py` 会把三组 light/dark SVG 写到
`book/assets/images/chl05/`。图 5.1 用短跑配置重新生成；图 5.2/5.3 是
机制示意图。图 5.4 是正文 Mermaid，不在此脚本。
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from train import TrainConfig, run_training

plt.switch_backend("Agg")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl05"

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
        "ok": "#047857",
        "warn": "#b45309",
        "bad": "#dc2626",
        "line": "#94a3b8",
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
        "ok": "#34d399",
        "warn": "#fbbf24",
        "bad": "#f87171",
        "line": "#64748b",
    },
}


def _save(fig: plt.Figure, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.svg", format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)


def _short_config() -> TrainConfig:
    """图用短跑配置；seed/数据/模型与正文一致。"""
    return TrainConfig(
        n_samples=256,
        in_dim=16,
        hidden=32,
        depth=2,
        batch_size=32,
        epochs=60,
        lr=0.01,
    )


def fig_gap(theme: str) -> None:
    """图 5.1：baseline 的 train/val 差距与 early stopping 的 best epoch。"""
    c = THEMES[theme]
    cfg = _short_config()
    baseline = run_training(cfg)
    early = run_training(TrainConfig(**{**cfg.to_dict(), "early_patience": 8}))

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), dpi=120)
    fig.set_facecolor(c["bg"])
    for ax, result, title in (
        (axes[0], baseline, "baseline：train 降、val 回升"),
        (axes[1], early, "early stopping：回到 best epoch"),
    ):
        ax.set_facecolor(c["bg"])
        history = result["history"]
        epochs = [item["epoch"] for item in history]
        train = [item["train_loss"] for item in history]
        val = [item["val_loss"] for item in history]
        ax.plot(epochs, train, color=c["accent"], linewidth=1.8, label="train")
        ax.plot(epochs, val, color=c["warn"], linewidth=1.8, label="val")
        ax.fill_between(epochs, train, val, color=c["warn"], alpha=0.12)
        best = int(result["best_epoch"])
        if best:
            ax.axvline(best, color=c["ok"], linestyle="--", linewidth=1.0)
            ax.text(best, max(val), f" best={best}", color=c["ok"], fontsize=8)
        ax.set_title(title, fontsize=10, color=c["fg"])
        ax.set_xlabel("epoch", fontsize=8, color=c["muted"])
        ax.set_ylabel("loss", fontsize=8, color=c["muted"])
        ax.tick_params(colors=c["muted"], labelsize=7)
        ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
        ax.legend(fontsize=7, facecolor=c["bg"], edgecolor=c["grid"], labelcolor=c["fg"])
        for spine in ax.spines.values():
            spine.set_color(c["grid"])
    fig.suptitle(
        "图 5-1  泛化差距与早停（本机短跑；具体读数以复跑为准）", fontsize=13, color=c["fg"]
    )
    fig.text(
        0.5,
        0.01,
        "阴影是 val−train 的差距；早停用 val 选 best，测试集不参与。",
        ha="center",
        fontsize=8,
        color=c["muted"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    _save(fig, f"fig-05-1-generalization-gap-{theme}")


def fig_norm_axes(theme: str) -> None:
    """图 5.2：(N,D) 上 BN 按列、LN 按行、RMSNorm 按行 RMS。"""
    c = THEMES[theme]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.8), dpi=120)
    fig.set_facecolor(c["bg"])
    n_rows, n_cols = 6, 8
    panels = [
        ("BN：按列统计", "每一列跨 batch", c["accent"], "col"),
        ("LN：按行统计", "每个样本跨特征", c["accent2"], "row"),
        ("RMSNorm：按行 RMS", "不减均值，只除 RMS", c["ok"], "row_rms"),
    ]
    for ax, (title, subtitle, color, mode) in zip(axes, panels, strict=True):
        ax.set_facecolor(c["bg"])
        ax.set_xlim(-0.5, n_cols - 0.5)
        ax.set_ylim(-0.5, n_rows - 0.5)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(c["grid"])
        for row in range(n_rows):
            for col in range(n_cols):
                face = c["box"]
                if mode == "col" and col == 3:
                    face = color
                if mode in {"row", "row_rms"} and row == 2:
                    face = color
                ax.add_patch(
                    FancyBboxPatch(
                        (col - 0.42, row - 0.42),
                        0.84,
                        0.84,
                        boxstyle="round,pad=0.02,rounding_size=0.06",
                        facecolor=face,
                        edgecolor=c["grid"],
                        linewidth=0.6,
                    )
                )
        ax.set_title(title, fontsize=10, color=c["fg"])
        ax.text(
            0.5,
            -0.12,
            subtitle,
            transform=ax.transAxes,
            ha="center",
            fontsize=8,
            color=c["muted"],
        )
    fig.suptitle("图 5-2  三种归一化的统计维度（N=6, D=8 示意）", fontsize=13, color=c["fg"])
    fig.text(
        0.5,
        0.01,
        "BN 用一列的 batch 统计；LN/RMSNorm 用一个样本的一行。",
        ha="center",
        fontsize=8,
        color=c["muted"],
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.92))
    _save(fig, f"fig-05-2-norm-axes-{theme}")


def _schedule_values(kind: str, total_steps: int = 100, warmup_frac: float = 0.1) -> list[float]:
    """按正文的公式算调度倍数；只用于画图。"""
    values: list[float] = []
    warmup_steps = max(1, int(total_steps * warmup_frac))
    for step in range(total_steps + 1):
        if kind == "constant":
            values.append(1.0)
        elif kind == "cosine":
            values.append(0.5 * (1.0 + math.cos(math.pi * step / total_steps)))
        else:
            if step < warmup_steps:
                values.append((step + 1) / warmup_steps)
            else:
                progress = min((step - warmup_steps) / max(1, total_steps - warmup_steps), 1.0)
                values.append(0.5 * (1.0 + math.cos(math.pi * progress)))
    return values


def fig_schedule(theme: str) -> None:
    """图 5.3：warmup+cosine 的形状，以及裁剪把大梯度拉回阈值。"""
    c = THEMES[theme]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0), dpi=120)
    fig.set_facecolor(c["bg"])

    ax = axes[0]
    ax.set_facecolor(c["bg"])
    steps = list(range(101))
    for kind, color, label in (
        ("constant", c["muted"], "constant"),
        ("cosine", c["accent2"], "cosine"),
        ("warmup-cosine", c["accent"], "warmup+cosine"),
    ):
        ax.plot(steps, _schedule_values(kind), color=color, linewidth=1.8, label=label)
    ax.set_title("学习率倍数：warmup + cosine", fontsize=10, color=c["fg"])
    ax.set_xlabel("optimizer step", fontsize=8, color=c["muted"])
    ax.set_ylabel("lr / base_lr", fontsize=8, color=c["muted"])
    ax.tick_params(colors=c["muted"], labelsize=7)
    ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
    ax.legend(fontsize=7, facecolor=c["bg"], edgecolor=c["grid"], labelcolor=c["fg"])
    for spine in ax.spines.values():
        spine.set_color(c["grid"])

    ax = axes[1]
    ax.set_facecolor(c["bg"])
    raw = [0.6, 0.9, 1.4, 2.2, 3.0, 2.5, 1.8, 1.2, 0.8, 0.6]
    clipped = [min(value, 1.0) for value in raw]
    xs = list(range(1, len(raw) + 1))
    ax.plot(xs, raw, marker="o", color=c["bad"], linewidth=1.5, label="pre-clip")
    ax.plot(xs, clipped, marker="s", color=c["ok"], linewidth=1.5, label="after clip")
    ax.axhline(1.0, color=c["muted"], linestyle="--", linewidth=0.8)
    ax.set_title("梯度裁剪：max_norm=1.0（示意）", fontsize=10, color=c["fg"])
    ax.set_xlabel("step", fontsize=8, color=c["muted"])
    ax.set_ylabel("grad norm", fontsize=8, color=c["muted"])
    ax.tick_params(colors=c["muted"], labelsize=7)
    ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
    ax.legend(fontsize=7, facecolor=c["bg"], edgecolor=c["grid"], labelcolor=c["fg"])
    for spine in ax.spines.values():
        spine.set_color(c["grid"])

    fig.suptitle(
        "图 5-3  调度形状与裁剪阈值（左为三种调度曲线，右为示意）",
        fontsize=13,
        color=c["fg"],
    )
    fig.text(
        0.5,
        0.01,
        "warmup 先升后降；裁剪把超过阈值的梯度按比例拉回，不改变方向。",
        ha="center",
        fontsize=8,
        color=c["muted"],
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.92))
    _save(fig, f"fig-05-3-lr-schedule-{theme}")


def main() -> None:
    for theme in ("light", "dark"):
        fig_gap(theme)
        fig_norm_axes(theme)
        fig_schedule(theme)
    print(f"wrote 6 SVG to {OUT_DIR}")


if __name__ == "__main__":
    main()
