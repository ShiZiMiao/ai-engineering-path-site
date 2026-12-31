"""生成合成商品图/读写 PNG，并把正文图 19.3 的 SVG 示意图写到 assets/。"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from data import make_image_array

DATA_DIR = Path(__file__).resolve().parent / "data"


def book_assets_dir() -> Path:
    """书内图目录；只在本书仓库的 code/shiguang/foundation/ch19 下使用。"""
    here = Path(__file__).resolve()
    if len(here.parents) < 5:
        raise SystemExit("--book-figure 只在本书仓库的 code/shiguang/foundation/ch19 下使用")
    return here.parents[4] / "book" / "assets" / "images" / "ch19"


def save_png(array: np.ndarray, path: Path) -> None:
    """把 uint8 的灰度/RGB 数组保存为 PNG；需要 Pillow。"""
    from PIL import Image

    if array.dtype != np.uint8:
        raise ValueError("array 必须是 uint8")
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path)


def load_image(path: Path) -> np.ndarray:
    """读取 PNG，返回 ndarray；np.array 会复制一份；需要 Pillow。"""
    from PIL import Image

    with Image.open(path) as image:
        return np.array(image)


def write_book_figure(path: Path) -> None:
    """把示意图模板写到正文引用位置；不是逐像素的数组输出。"""
    source = Path(__file__).resolve().parent / "figure_19_3.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        type=Path,
        default=DATA_DIR / "sample_image.png",
        help="普通运行时保存的 PNG 路径",
    )
    parser.add_argument(
        "--book-figure",
        action="store_true",
        help="把正文图 19.3 的 SVG 示意图写到 assets/images/ch19/",
    )
    args = parser.parse_args()

    if args.book_figure:
        output = book_assets_dir() / "fig-19-3-image-grayscale.svg"
        write_book_figure(output)
    else:
        output = args.out
        save_png(make_image_array(), output)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
