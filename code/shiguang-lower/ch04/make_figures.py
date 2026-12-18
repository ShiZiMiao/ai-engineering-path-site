"""第 4 章书内图生成器：曲线形态、四层地图、三探针读数。

运行 `python make_figures.py` 会把图 1/2/4 的 light/dark SVG 写到
`book/assets/images/chl04/`。图 3 是正文 Mermaid，不在此脚本。图 1/4
用短跑配置重新生成；没有 artifacts CSV 时不内置假数，直接跑本机短跑。
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from probes import initial_loss_report, lr_probe, overfit_one_batch
from train import TrainConfig, run_training

plt.switch_backend("Agg")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl04"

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


def _box(ax, x, y, w, h, text, color, edge, fg, size=10):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.03",
            facecolor=color,
            edgecolor=edge,
            linewidth=1.3,
        )
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=fg)


def _short_config() -> TrainConfig:
    """图用短跑配置；seed/数据/模型与正文一致。"""
    return TrainConfig(n_samples=512, epochs=30, batch_size=64, hidden=16, depth=2)


def fig_loss_shapes(theme: str) -> None:
    """图 1：四种曲线形态（平、缓降、震荡/NaN）。"""
    c = THEMES[theme]
    cfg = _short_config()
    cases = [
        ("缓降（baseline）", "none", c["ok"]),
        ("平（lr-low）", "lr-low", c["warn"]),
        ("震荡/炸（lr-high）", "lr-high", c["bad"]),
        ("NaN（nan）", "nan", c["accent2"]),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 5.8), dpi=120)
    fig.set_facecolor(c["bg"])
    for ax, (title, bug, color) in zip(axes.reshape(-1), cases, strict=True):
        ax.set_facecolor(c["bg"])
        result = run_training(cfg, bug)
        history = result["history"]
        epochs = [item["epoch"] for item in history]
        losses = [item["train_loss"] for item in history]
        finite = [(e, v) for e, v in zip(epochs, losses, strict=True) if math.isfinite(v)]
        if finite:
            ax.plot(
                [e for e, _ in finite],
                [v for _, v in finite],
                color=color,
                linewidth=1.8,
            )
        else:
            ax.text(0.5, 0.5, "loss = NaN", ha="center", va="center", color=color)
        ax.axhline(math.log(2), color=c["muted"], linestyle="--", linewidth=0.8)
        ax.set_title(title, fontsize=10, color=c["fg"])
        ax.set_xlabel("epoch", fontsize=8, color=c["muted"])
        ax.set_ylabel("train loss", fontsize=8, color=c["muted"])
        ax.tick_params(colors=c["muted"], labelsize=7)
        ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
        for spine in ax.spines.values():
            spine.set_color(c["grid"])
    fig.suptitle(
        "图 4-1  四种 loss 曲线形态（本机短跑；seed=404）",
        fontsize=14,
        color=c["fg"],
    )
    fig.text(
        0.5,
        0.01,
        "虚线是 ln2≈0.693；短跑配置只示意形态，不是模型质量结论。",
        ha="center",
        fontsize=8,
        color=c["muted"],
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    _save(fig, f"fig-04-1-loss-shapes-{theme}")


def fig_cause_map(theme: str) -> None:
    """图 2：十种原因的四层地图与排查顺序。"""
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(9.6, 6.2), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.axis("off")
    ax.text(0.3, 6.65, "图 4-2  十种原因的四层地图", fontsize=15, color=c["fg"])
    ax.text(
        0.3,
        6.35,
        "先按层定位，再按代价从低到高排查；十种是地图，不是逐条试的清单。",
        fontsize=8,
        color=c["muted"],
    )
    _box(
        ax, 3.1, 5.95, 3.8, 0.45, "loss 不降 / 不收敛 / 震荡 / NaN", c["box"], c["bad"], c["fg"], 10
    )
    layers = [
        ("数据层", "no-scale 输入尺度\nmisalign 标签错位\nnan 输入/标签 NaN", 4.8, c["accent"]),
        ("模型/损失层", "double-sigmoid\nzero-init\ncapacity 容量不足", 3.55, c["accent2"]),
        ("优化/超参层", "lr-high\nlr-low", 2.3, c["warn"]),
        ("代码/工程层", "no-zero-grad\npartial-optimizer", 1.05, c["bad"]),
    ]
    ax.add_patch(
        FancyArrowPatch(
            (0.25, 5.9),
            (0.25, 0.95),
            arrowstyle="->",
            mutation_scale=10,
            color=c["line"],
        )
    )
    for title, body, y, edge in layers:
        _box(ax, 0.5, y, 2.2, 0.9, title, c["box"], edge, c["fg"], 10)
        _box(ax, 2.9, y, 6.6, 0.9, body, c["bg"], edge, c["fg"], 9)
    _box(
        ax,
        0.5,
        0.2,
        9.0,
        0.75,
        "排查顺序：读数可信 → 初始 loss/数据体检 → 单批过拟合 → "
        "参数/梯度/激活 → 代码审查/最小复现 → 记录/复跑",
        c["box2"],
        c["ok"],
        c["fg"],
        9,
    )
    _save(fig, f"fig-04-2-cause-map-{theme}")


def fig_probes(theme: str) -> None:
    """图 4：三个探针的读数。"""
    c = THEMES[theme]
    cfg = _short_config()
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.9), dpi=120)
    fig.set_facecolor(c["bg"])

    # 左：初始 loss vs ln2
    ax = axes[0]
    ax.set_facecolor(c["bg"])
    bugs = ["none", "zero-init", "double-sigmoid", "no-scale"]
    labels = ["healthy", "zero-init", "dbl-sigmoid", "no-scale"]
    raw_values = [float(initial_loss_report(cfg, bug)["initial_loss"]) for bug in bugs]
    values = [value if math.isfinite(value) else 1.5 for value in raw_values]
    colors = [c["ok"], c["warn"], c["accent2"], c["bad"]]
    ax.bar(labels, values, color=colors, alpha=0.85)
    for index, value in enumerate(raw_values):
        if not math.isfinite(value):
            ax.text(index, 1.55, "NaN/Inf", ha="center", fontsize=8, color=c["bad"])
    ax.axhline(math.log(2), color=c["muted"], linestyle="--", linewidth=0.8)
    ax.set_title("初始 loss vs ln2", fontsize=10, color=c["fg"])
    ax.set_ylabel("loss", fontsize=8, color=c["muted"])
    ax.tick_params(colors=c["muted"], labelsize=7)
    ax.grid(True, axis="y", color=c["grid"], linewidth=0.5, alpha=0.6)

    # 中：单批过拟合
    ax = axes[1]
    ax.set_facecolor(c["bg"])
    cases = [
        ("healthy", "none", c["ok"]),
        ("misalign", "misalign", c["bad"]),
        ("zero-init", "zero-init", c["warn"]),
    ]
    for label, bug, color in cases:
        report = overfit_one_batch(cfg, bug, steps=200, batch_size=32)
        losses = [float(v) for v in report["losses"]]
        ax.plot(range(1, len(losses) + 1), losses, label=label, color=color, linewidth=1.6)
    ax.set_title("单批过拟合（32 条）", fontsize=10, color=c["fg"])
    ax.set_xlabel("step", fontsize=8, color=c["muted"])
    ax.set_ylabel("loss", fontsize=8, color=c["muted"])
    ax.tick_params(colors=c["muted"], labelsize=7)
    ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
    ax.legend(fontsize=7, facecolor=c["bg"], edgecolor=c["grid"], labelcolor=c["fg"])

    # 右：lr probe
    ax = axes[2]
    ax.set_facecolor(c["bg"])
    rows = lr_probe(cfg, (1e-4, 1e-3, 1e-2, 1e-1, 1.0), steps=30, samples=256)
    ax.plot(
        [row["lr"] for row in rows],
        [row["last_loss"] for row in rows],
        marker="o",
        color=c["accent"],
    )
    ax.set_xscale("log")
    ax.set_title("lr probe 末 loss", fontsize=10, color=c["fg"])
    ax.set_xlabel("lr", fontsize=8, color=c["muted"])
    ax.set_ylabel("last loss", fontsize=8, color=c["muted"])
    ax.tick_params(colors=c["muted"], labelsize=7)
    ax.grid(True, color=c["grid"], linewidth=0.5, alpha=0.6)
    ax.axhline(math.log(2), color=c["muted"], linestyle="--", linewidth=0.8)

    fig.suptitle("图 4-4  三个初步探针（本机短跑；seed=404）", fontsize=14, color=c["fg"])
    fig.text(
        0.5,
        0.01,
        "只判断“起点/小样本/步长”是否离谱；不是调参，也不是模型评测。",
        ha="center",
        fontsize=8,
        color=c["muted"],
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    _save(fig, f"fig-04-4-probes-{theme}")


def main() -> None:
    for theme in ("light", "dark"):
        fig_loss_shapes(theme)
        fig_cause_map(theme)
        fig_probes(theme)
    print(f"wrote 6 SVG to {OUT_DIR}")


if __name__ == "__main__":
    main()
