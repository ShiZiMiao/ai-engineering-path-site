"""Render the optional best-of-N curve from results/hacking.csv.

No matplotlib dependency: the two series are normalized to [0, 1] and drawn
as simple SVG polylines.  If the CSV is absent, the script skips and prints a
message; the chapter then uses the CSV/table instead of a figure.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
CSV_PATH = BASE / "code" / "shiguang" / "foundation" / "ch49" / "results" / "hacking.csv"
OUT_DIR = BASE / "book" / "assets" / "images" / "ch49"

WIDTH = 920
HEIGHT = 380


def load_rows(path: Path) -> list[dict[str, float]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            {
                "n": float(row["n"]),
                "rm": float(row["mean_rm_score"]),
                "utility": float(row["mean_utility"]),
            }
            for row in reader
        ]


def normalize(values: list[float]) -> list[float]:
    low, high = min(values), max(values)
    if math.isclose(low, high):
        return [0.5 for _ in values]
    return [(value - low) / (high - low) for value in values]


def build_svg(rows: list[dict[str, float]], dark: bool) -> str:
    background = "#0f172a" if dark else "#ffffff"
    title_color = "#f8fafc" if dark else "#111827"
    muted = "#94a3b8" if dark else "#6b7280"
    grid = "#334155" if dark else "#e5e7eb"
    rm_color = "#60a5fa" if dark else "#2563eb"
    utility_color = "#34d399" if dark else "#059669"

    left, right, top, bottom = 70, 40, 80, 70
    plot_width = WIDTH - left - right
    plot_height = HEIGHT - top - bottom
    xs = [math.log2(row["n"]) for row in rows]
    x_min, x_max = min(xs), max(xs)
    if math.isclose(x_min, x_max):
        x_max = x_min + 1.0

    def x_pos(index: int) -> float:
        return left + (xs[index] - x_min) / (x_max - x_min) * plot_width

    def y_pos(value: float) -> float:
        return top + (1.0 - value) * plot_height

    rm_values = normalize([row["rm"] for row in rows])
    utility_values = normalize([row["utility"] for row in rows])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        'aria-label="best-of-N 曲线：奖励模型分与真实效用（各自归一化）">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{background}"/>',
        f'<text x="36" y="42" font-family="sans-serif" font-size="21" font-weight="700" '
        f'fill="{title_color}">best-of-N：奖励模型分与真实效用</text>',
        f'<text x="36" y="66" font-family="sans-serif" font-size="13" fill="{muted}">'
        "两条线各自归一化到 [0,1]；原始值见 results/hacking.csv</text>",
    ]
    for step in range(5):
        y = top + step * plot_height / 4
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_width}" y2="{y:.1f}" '
            f'stroke="{grid}" stroke-width="1"/>'
        )
    for index, row in enumerate(rows):
        x = x_pos(index)
        parts.append(
            f'<text x="{x:.1f}" y="{HEIGHT - 42}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="12" fill="{muted}">{int(row["n"])}</text>'
        )
    parts.append(
        f'<text x="{left + plot_width / 2:.1f}" y="{HEIGHT - 16}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="13" fill="{muted}">N（对数刻度）</text>'
    )

    for values, color, label in (
        (rm_values, rm_color, "奖励模型分"),
        (utility_values, utility_color, "真实效用"),
    ):
        points = " ".join(
            f"{x_pos(index):.1f},{y_pos(value):.1f}" for index, value in enumerate(values)
        )
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
        for index, value in enumerate(values):
            parts.append(
                f'<circle cx="{x_pos(index):.1f}" cy="{y_pos(value):.1f}" r="4" fill="{color}"/>'
            )

    legend_y = 106
    parts.append(
        f'<line x1="{WIDTH - 240}" y1="{legend_y}" x2="{WIDTH - 210}" y2="{legend_y}" '
        f'stroke="{rm_color}" stroke-width="3"/>'
    )
    parts.append(
        f'<text x="{WIDTH - 200}" y="{legend_y + 5}" font-family="sans-serif" '
        f'font-size="13" fill="{title_color}">奖励模型分</text>'
    )
    parts.append(
        f'<line x1="{WIDTH - 240}" y1="{legend_y + 24}" x2="{WIDTH - 210}" y2="{legend_y + 24}" '
        f'stroke="{utility_color}" stroke-width="3"/>'
    )
    parts.append(
        f'<text x="{WIDTH - 200}" y="{legend_y + 29}" font-family="sans-serif" '
        f'font-size="13" fill="{title_color}">真实效用</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    if not CSV_PATH.exists():
        print(f"skip: {CSV_PATH} not found; run `python main.py hack` first")
        return 0
    rows = load_rows(CSV_PATH)
    if not rows:
        print("skip: empty hacking.csv")
        return 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "fig-49-4-hacking-curve-light.svg").write_text(
        build_svg(rows, dark=False), encoding="utf-8"
    )
    (OUT_DIR / "fig-49-4-hacking-curve-dark.svg").write_text(
        build_svg(rows, dark=True), encoding="utf-8"
    )
    print(f"wrote {OUT_DIR / 'fig-49-4-hacking-curve-light.svg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
