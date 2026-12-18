"""Draw an optional CI-width figure only when measured CI results exist.

The chapter's CI table is table 14.8; this figure is not referenced in the
chapter.  If ``results/ci.csv`` is missing, the script prints a note and exits
successfully; it never fabricates a curve.
"""

from __future__ import annotations

import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results" / "ci.csv"
OUT_DIR = BASE.parents[2] / "book" / "assets" / "images" / "chl14"

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2937",
        "grid": "#d1d5db",
        "v1": "#2563eb",
        "v2": "#d97706",
    },
    "dark": {
        "bg": "#0f172a",
        "fg": "#e5e7eb",
        "grid": "#334155",
        "v1": "#60a5fa",
        "v2": "#fbbf24",
    },
}


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _svg(rows: list[dict[str, str]], theme: str) -> str:
    colors = THEMES[theme]
    width, height = 760, 380
    left, top, plot_w, plot_h = 70, 40, 640, 270
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f'<rect width="{width}" height="{height}" fill="{colors["bg"]}"/>',
        f'<text x="{left}" y="24" fill="{colors["fg"]}" font-size="16">'
        "通过率与 95% Wilson 区间（实测 CSV）</text>",
    ]
    for tick in range(0, 101, 20):
        y = top + plot_h - plot_h * tick / 100
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
            f'stroke="{colors["grid"]}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" fill="{colors["fg"]}" '
            f'font-size="12" text-anchor="end">{tick}%</text>'
        )
    group = plot_w / max(len(rows), 1)
    bar_w = min(34.0, group / 3.0)
    for index, row in enumerate(rows):
        center = left + group * (index + 0.5)
        for offset, system, color in (
            (-bar_w / 1.6, "v1", colors["v1"]),
            (bar_w / 1.6, "v2", colors["v2"]),
        ):
            rate = float(row[f"{system}_rate"])
            low = float(row[f"{system}_low"])
            high = float(row[f"{system}_high"])
            x = center + offset - bar_w / 2
            y = top + plot_h - plot_h * rate
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" '
                f'height="{plot_h * rate:.1f}" fill="{color}" opacity="0.85"/>'
            )
            low_y = top + plot_h - plot_h * low
            high_y = top + plot_h - plot_h * high
            parts.append(
                f'<line x1="{x + bar_w / 2:.1f}" y1="{low_y:.1f}" '
                f'x2="{x + bar_w / 2:.1f}" y2="{high_y:.1f}" '
                f'stroke="{colors["fg"]}" stroke-width="2"/>'
            )
        parts.append(
            f'<text x="{center:.1f}" y="{top + plot_h + 22}" fill="{colors["fg"]}" '
            f'font-size="12" text-anchor="middle">n={row["n"]}</text>'
        )
    parts.append(
        f'<text x="{left}" y="{height - 18}" fill="{colors["fg"]}" font-size="12">'
        "蓝=v1，橙=v2；竖线是 95% Wilson 区间。数据来自 results/ci.csv。</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    if not RESULTS.exists():
        print(f"missing {RESULTS}; skip optional CI figure (no fabricated curve)")
        return 0
    rows = _read_rows(RESULTS)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        path = OUT_DIR / f"fig-ci-width-{theme}.svg"
        path.write_text(_svg(rows, theme), encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
