"""生成图 35.2：按价格段的 T1 MAE（基线 vs 模型），浅色/深色成对。

只用于这一张图；正文的精确读数在表 35.6。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis import price_band_summary
from compare import best_primary_price_model, run_price_comparison, select_price_model
from data import load_data
from models import make_price_models, predict_price

plt.switch_backend("Agg")


def _style(dark: bool) -> dict[str, str]:
    if dark:
        return {
            "bg": "#151a21",
            "text": "#e6e6e6",
            "grid": "#3a3a3a",
            "baseline": "#9a9a9a",
            "model": "#6ea8fe",
        }
    return {
        "bg": "#ffffff",
        "text": "#222222",
        "grid": "#dddddd",
        "baseline": "#9a9a9a",
        "model": "#4c78a8",
    }


def _plot(data, path: Path, dark: bool, model_label: str = "模型") -> None:
    colors = _style(dark)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    fig.patch.set_facecolor(colors["bg"])
    ax.set_facecolor(colors["bg"])
    x = np.arange(len(data))
    width = 0.36
    ax.bar(
        x - width / 2,
        data["baseline_mae"],
        width,
        label="基线（分层中位数）",
        color=colors["baseline"],
    )
    ax.bar(
        x + width / 2,
        data["model_mae"],
        width,
        label=model_label,
        color=colors["model"],
    )
    for i, row in data.iterrows():
        top = max(float(row["baseline_mae"]), float(row["model_mae"]))
        ax.text(
            x[i],
            top * 1.03 + 0.4,
            f"n={int(row['n'])}",
            ha="center",
            va="bottom",
            fontsize=8,
            color=colors["text"],
        )
    ax.set_xticks(x, data["price_band"])
    ax.set_ylabel("MAE（元）", color=colors["text"])
    ax.set_title(
        f"按价格段的 T1 误差：基线 vs {model_label}（val）",
        color=colors["text"],
        fontsize=11,
    )
    ax.tick_params(colors=colors["text"])
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(colors["grid"])
    ax.legend(frameon=False, labelcolor=colors["text"], fontsize=8)
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=colors["bg"])
    plt.close(fig)


def generate(seed: int = 2035, out: str | None = None) -> list[Path]:
    _raw, splits = load_data(seed)
    rows, price = run_price_comparison(splits.train, splits.val)
    selected = select_price_model(rows)
    name = selected if selected != "baseline" else best_primary_price_model(rows)
    label = "模型" if selected != "baseline" else "诊断模型"
    model = make_price_models()[name]
    model.fit(price.x_train, price.y_train)
    pred = predict_price(model, price.x_val)
    data = price_band_summary(price.val_sold, price.baseline_val, pred)
    if data.empty:
        raise RuntimeError("没有可画的价格段")
    if out:
        target = Path(out)
    else:
        root = Path(__file__).resolve().parents[3]
        target = root / "book" / "assets" / "images" / "ch35"
    target.mkdir(parents=True, exist_ok=True)
    light = target / "fig-35-2-error-by-price-light.svg"
    dark = target / "fig-35-2-error-by-price-dark.svg"
    _plot(data, light, dark=False, model_label=label)
    _plot(data, dark, dark=True, model_label=label)
    return [light, dark]
