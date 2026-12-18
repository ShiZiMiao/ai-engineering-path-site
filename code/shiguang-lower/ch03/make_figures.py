"""第 3 章书内图生成器：CPU/GPU 分工、四笔账、batch 扫描、AMP+累积。

运行 `python make_figures.py` 会把 4 组 light/dark SVG 写到
`book/assets/images/chl03/`。图 3 读取 `artifacts/chl03_bench_cpu.csv`
（可选 `chl03_bench_cuda.csv`）；没有本地 CSV 时使用 CPU_BENCH_FALLBACK
里的作者环境读数（不是当前机器实测），GPU 无 CSV 则不画点。当前仓库中的
SVG 已落盘；脚本复跑会覆盖，需做视觉核对。
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.switch_backend("Agg")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "book/assets/images/chl03"
ARTIFACT_DIR = BASE_DIR / "artifacts"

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

LEDGER = {
    8: {"params": 8.3, "grads": 8.3, "optimizer": 16.5, "activations": 0.2, "overhead": 5.0},
    128: {"params": 8.3, "grads": 8.3, "optimizer": 16.5, "activations": 3.0, "overhead": 5.4},
    512: {"params": 8.3, "grads": 8.3, "optimizer": 16.5, "activations": 12.0, "overhead": 6.8},
}

# 主编本机 20 步（warmup 5）的 CPU 读数；没有 CSV 时用它复现图 3-3。
CPU_BENCH_FALLBACK = [
    {"batch": "8", "step_ms": "7.423", "samples_per_s": "1077.8", "status": "ok"},
    {"batch": "32", "step_ms": "8.005", "samples_per_s": "3997.7", "status": "ok"},
    {"batch": "128", "step_ms": "14.471", "samples_per_s": "8845.0", "status": "ok"},
]


def _save(fig: plt.Figure, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.svg", format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)


def _box(ax, x, y, w, h, text, color, edge, fg, size=11):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.03",
            facecolor=color,
            edgecolor=edge,
            linewidth=1.4,
        )
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=fg)


def fig_cpu_gpu(theme: str) -> None:
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    ax.text(0.3, 5.3, "图 3-1  CPU 与 GPU：分工不同，不是替代", fontsize=16, color=c["fg"])
    ax.text(
        0.3,
        5.02,
        "同一套张量运算，放在哪种设备上更快，取决于并行度和数据搬运。",
        fontsize=9,
        color=c["muted"],
    )
    _box(ax, 0.3, 1.4, 4.2, 3.2, "", c["box"], c["accent"], c["fg"], 1)
    _box(ax, 5.5, 1.4, 4.2, 3.2, "", c["box2"], c["accent2"], c["fg"], 1)
    ax.text(2.4, 4.25, "CPU", fontsize=15, color=c["accent"], ha="center")
    ax.text(7.6, 4.25, "GPU", fontsize=15, color=c["accent2"], ha="center")
    for row in range(2):
        for col in range(2):
            _box(
                ax,
                0.75 + col * 1.7,
                1.85 + row * 1.0,
                1.4,
                0.7,
                "复杂核",
                c["bg"],
                c["accent"],
                c["fg"],
                9,
            )
    for row in range(4):
        for col in range(8):
            _box(
                ax,
                5.85 + col * 0.46,
                1.85 + row * 0.42,
                0.36,
                0.3,
                "",
                c["bg"],
                c["accent2"],
                c["fg"],
                1,
            )
    ax.text(2.4, 1.55, "少量复杂核：串行、分支、控制", fontsize=9, color=c["accent"], ha="center")
    ax.text(
        7.6,
        1.55,
        "大量简单核：并行算术（大矩阵/大 batch）",
        fontsize=9,
        color=c["accent2"],
        ha="center",
    )
    _box(ax, 0.3, 0.25, 4.3, 0.8, "大矩阵 / 大 batch → GPU 占优", c["box"], c["accent"], c["fg"], 9)
    _box(
        ax,
        5.4,
        0.25,
        4.3,
        0.8,
        "小 tensor / 频繁搬运 → CPU 可能更快",
        c["box2"],
        c["accent2"],
        c["fg"],
        9,
    )
    _save(fig, f"fig-03-1-cpu-vs-gpu-{theme}")


def fig_ledger(theme: str) -> None:
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    batches = list(LEDGER)
    keys = ["params", "grads", "optimizer", "activations", "overhead"]
    colors = [c["accent"], c["accent2"], "#0891b2", c["warn"], c["line"]]
    labels = ["参数", "梯度", "优化器状态", "激活值", "临时开销"]
    bottom = [0.0, 0.0, 0.0]
    for key, color, label in zip(keys, colors, labels, strict=True):
        values = [LEDGER[b][key] for b in batches]
        ax.bar(
            [str(b) for b in batches],
            values,
            bottom=bottom,
            color=color,
            edgecolor=c["bg"],
            linewidth=1,
            label=label,
            width=0.55,
        )
        bottom = [a + b for a, b in zip(bottom, values, strict=True)]
    ax.set_ylabel("MB", color=c["muted"])
    ax.set_xlabel("batch", color=c["muted"])
    ax.set_title(
        "图 3-2  训练显存的四笔主账 + 临时开销（估算，约 2.1M 参数，FP32，Adam）",
        color=c["fg"],
        fontsize=14,
    )
    ax.tick_params(colors=c["muted"])
    ax.grid(axis="y", color=c["grid"], linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(c["grid"])
    for index, batch in enumerate(batches):
        total = sum(LEDGER[batch].values())
        ax.text(index, total + 1.0, f"{total:.1f} MB", ha="center", color=c["fg"], fontsize=9)
    ax.legend(
        frameon=False,
        labelcolor=c["fg"],
        fontsize=8,
        ncol=5,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
    )
    ax.text(
        0.0,
        -0.28,
        "估算不是实测；参数/梯度/优化器状态不随 batch 变，激活值随 batch 涨。",
        transform=ax.transAxes,
        color=c["muted"],
        fontsize=8,
    )
    _save(fig, f"fig-03-2-vram-ledger-{theme}")


def _read_bench(device: str) -> list[dict[str, str]]:
    path = ARTIFACT_DIR / f"chl03_bench_{device}.csv"
    if not path.exists():
        return CPU_BENCH_FALLBACK if device == "cpu" else []
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    filtered = [
        row
        for row in rows
        if row.get("status", "ok") == "ok" and row.get("step_ms", "") not in {"", "n/a"}
    ]
    if filtered:
        return filtered
    return CPU_BENCH_FALLBACK if device == "cpu" else []


def fig_batch(theme: str) -> None:
    c = THEMES[theme]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 5.4), dpi=120)
    fig.set_facecolor(c["bg"])
    fig.suptitle("图 3-3  batch 扫描：本机 CPU 实测（20 步）", color=c["fg"], fontsize=14)
    for ax, metric, ylabel in zip(
        axes, ["step_ms", "samples_per_s"], ["step time (ms)", "samples / s"], strict=True
    ):
        ax.set_facecolor(c["bg"])
        ax.set_xscale("log", base=2)
        ax.set_xlabel("batch size", color=c["muted"])
        ax.set_ylabel(ylabel, color=c["muted"])
        ax.tick_params(colors=c["muted"])
        ax.grid(color=c["grid"], linewidth=0.8, alpha=0.7)
        for spine in ax.spines.values():
            spine.set_color(c["grid"])
        rows = _read_bench("cpu")
        if rows:
            xs = [int(row["batch"]) for row in rows]
            ys = [float(row[metric]) for row in rows]
            ax.plot(xs, ys, "o-", color=c["accent"], label="cpu")
        rows_gpu = _read_bench("cuda")
        if rows_gpu:
            xs = [int(row["batch"]) for row in rows_gpu]
            ys = [float(row[metric]) for row in rows_gpu]
            ax.plot(xs, ys, "s--", color=c["accent2"], label="cuda")
        if not rows and not rows_gpu:
            ax.text(
                0.5,
                0.5,
                "运行 bench 后回填",
                transform=ax.transAxes,
                ha="center",
                va="center",
                color=c["muted"],
                fontsize=10,
            )
        if rows or rows_gpu:
            ax.legend(frameon=False, labelcolor=c["fg"])
    fig.text(
        0.5,
        0.02,
        "本机 CPU 实测：batch 8/32/128；512 无点。CPU 无 VRAM；GPU 曲线需另跑。",
        ha="center",
        color=c["muted"],
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    _save(fig, f"fig-03-3-batch-scaling-{theme}")


def fig_amp_accum(theme: str) -> None:
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=120)
    fig.set_facecolor(c["bg"])
    ax.set_facecolor(c["bg"])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    ax.text(
        0.3, 5.3, "图 3-4  AMP + 梯度累积：一个 optimizer step 的路径", fontsize=16, color=c["fg"]
    )
    ax.text(
        0.3,
        5.02,
        "K = accum_steps；每个微批都前向/反向，每 K 个微批才更新一次参数。",
        fontsize=9,
        color=c["muted"],
    )
    boxes = [
        (0.3, 2.3, 1.5, 0.9, "微批 xb\n(B=8)", c["box"], c["accent"]),
        (2.1, 2.3, 1.6, 0.9, "autocast 前向\nFP16 激活", c["box2"], c["accent2"]),
        (4.0, 2.3, 1.6, 0.9, "loss / K", c["box"], c["accent"]),
        (5.9, 2.3, 1.7, 0.9, "scaler.scale\nbackward", c["box2"], c["accent2"]),
        (8.0, 2.2, 1.6, 1.0, "每 K 个微批?", c["box"], c["warn"]),
    ]
    for x, y, w, h, text, color, edge in boxes:
        _box(ax, x, y, w, h, text, color, edge, c["fg"], 9)
    for x1, x2 in [(1.8, 2.1), (3.7, 4.0), (5.6, 5.9), (7.6, 8.0)]:
        ax.add_patch(
            FancyArrowPatch(
                (x1, 2.75), (x2, 2.75), arrowstyle="->", mutation_scale=10, color=c["line"]
            )
        )
    _box(ax, 8.0, 0.9, 1.6, 0.8, "step / update\nzero_grad", c["box"], c["ok"], c["fg"], 9)
    _box(ax, 4.0, 0.9, 1.6, 0.8, "下一个微批\n不更新参数", c["box"], c["line"], c["fg"], 9)
    ax.add_patch(
        FancyArrowPatch((8.8, 2.2), (8.8, 1.7), arrowstyle="->", mutation_scale=10, color=c["ok"])
    )
    ax.add_patch(
        FancyArrowPatch(
            (8.0, 2.45),
            (5.6, 1.55),
            arrowstyle="->",
            mutation_scale=10,
            color=c["line"],
            linestyle="--",
        )
    )
    ax.text(8.9, 1.95, "是", fontsize=8, color=c["ok"])
    ax.text(6.7, 1.8, "否", fontsize=8, color=c["muted"])
    ax.text(
        0.3,
        0.25,
        "参数/梯度/优化器状态通常仍是 FP32；激活值/部分计算走低精度。",
        fontsize=8,
        color=c["muted"],
    )
    _save(fig, f"fig-03-4-amp-grad-accum-{theme}")


def main() -> None:
    for theme in ("light", "dark"):
        fig_cpu_gpu(theme)
        fig_ledger(theme)
        fig_batch(theme)
        fig_amp_accum(theme)
    print(f"wrote 8 SVG to {OUT_DIR}")


if __name__ == "__main__":
    main()
