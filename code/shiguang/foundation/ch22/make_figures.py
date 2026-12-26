"""生成书内 5 张图 × light/dark 两版。"""

from __future__ import annotations

import argparse
from pathlib import Path

from charts import create_all_charts
from load import load_dataset

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_OUT = REPO_ROOT / "book" / "assets" / "images" / "ch22"


def main() -> None:
    parser = argparse.ArgumentParser(description="生成第 22 章书内图表")
    parser.add_argument("--theme", choices=["light", "dark", "both"], default="both")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    lines, _ = load_dataset()
    themes = ["light", "dark"] if args.theme == "both" else [args.theme]
    for theme in themes:
        paths = create_all_charts(lines, args.out, theme)
        for path in paths:
            print(path)


if __name__ == "__main__":
    main()
