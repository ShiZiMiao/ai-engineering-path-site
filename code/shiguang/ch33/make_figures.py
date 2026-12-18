"""生成实测分组柱状图（light/dark SVG）。

运行：`python make_figures.py`（在本目录）。输出 `fig-33-1-measured-*.svg`，
不覆盖正文当前引用的读法示意 `fig-33-1-fairness-*.svg`。

注意：若人工把实测图替换进正文图 33.1，必须同步更新 QMD 图注、§1 读图说明
与 `fig-alt`；否则“只给读法、不预填方向”的说明会与实测柱状图冲突。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from audit import fit_scores
from data import load_data
from metrics import group_report

matplotlib.use("Agg", force=True)
OUT = Path(__file__).resolve().parents[3] / "book" / "assets" / "images" / "ch33"
THRESHOLD = 0.5
LIGHT = {"bg": "#ffffff", "fg": "#1f2937", "grid": "#d1d5db", "bars": ["#2f6f9f", "#c46a3a"]}
DARK = {"bg": "#111827", "fg": "#e5e7eb", "grid": "#374151", "bars": ["#7fb3d5", "#e8a87c"]}


def _figure(theme: dict, suffix: str) -> None:
    _df, splits = load_data()
    _, scores = fit_scores(splits.train, splits.test)
    pred = (scores >= THRESHOLD).astype(int)
    report = group_report(splits.test, pred).set_index("group")
    metrics = ["selection_rate", "tpr", "fpr"]
    labels = ["选择率", "TPR", "FPR"]
    x = np.arange(len(metrics))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    for offset, (group, color) in enumerate(zip(("甲", "乙"), theme["bars"], strict=True)):
        values = [float(report.loc[group, m]) for m in metrics]
        bars = ax.bar(x + (offset - 0.5) * width, values, width, color=color, label=f"{group}组")
        for bar, value in zip(bars, values, strict=True):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 0.01,
                f"{value:.2f}",
                ha="center",
                va="bottom",
                color=theme["fg"],
                fontsize=8,
            )

    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("比例", color=theme["fg"])
    ax.set_title(f"固定阈值 {THRESHOLD} 下的分组指标", color=theme["fg"])
    ax.tick_params(colors=theme["fg"])
    for spine in ax.spines.values():
        spine.set_color(theme["grid"])
    ax.grid(axis="y", color=theme["grid"], linewidth=0.5, alpha=0.5)
    ax.legend(frameon=False, labelcolor=theme["fg"])
    fig.patch.set_facecolor(theme["bg"])
    ax.set_facecolor(theme["bg"])
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"fig-33-1-measured-{suffix}.svg", format="svg", facecolor=theme["bg"])
    plt.close(fig)


def main() -> None:
    for theme, suffix in ((LIGHT, "light"), (DARK, "dark")):
        _figure(theme, suffix)
    print(f"figures written to {OUT}")


if __name__ == "__main__":
    main()
