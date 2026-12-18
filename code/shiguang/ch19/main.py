"""ch19 命令行入口：baseline/vectorized/arrays/broadcast/image/benchmark。"""

from __future__ import annotations

import argparse
import statistics
import time
from pathlib import Path

from arrays import run as run_arrays
from baseline import THRESHOLD, mean_and_outliers_loop
from baseline import run as run_baseline
from broadcast import run as run_broadcast
from data import make_image_array, make_prices
from image_ops import (
    adjust_brightness,
    channel_means,
    crop,
    downscale,
    flip_horizontal,
    to_grayscale,
)
from make_image import load_image, save_png
from vectorize import mean_and_outliers
from vectorize import run as run_vectorized

DATA_DIR = Path(__file__).resolve().parent / "data"
EXPORTS_DIR = Path(__file__).resolve().parent / "exports"


def benchmark(n: int = 1_000_000, seed: int = 42, repeats: int = 3) -> None:
    """同一数据、同一操作，预热一次后重复计时，打印中位数。"""
    prices = make_prices(n=n, seed=seed)
    prices_list = prices.tolist()

    mean_and_outliers_loop(prices_list, THRESHOLD)
    mean_and_outliers(prices, THRESHOLD)

    loop_times: list[float] = []
    numpy_times: list[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        mean_and_outliers_loop(prices_list, THRESHOLD)
        loop_times.append(time.perf_counter() - start)

        start = time.perf_counter()
        mean_and_outliers(prices, THRESHOLD)
        numpy_times.append(time.perf_counter() - start)

    print(f"n={n} repeats={repeats}")
    print(f"loop_median_seconds={statistics.median(loop_times):.4f}")
    print(f"numpy_median_seconds={statistics.median(numpy_times):.4f}")


def run_image() -> None:
    """生成/读取合成图，打印形状，保存裁剪/灰度/亮度结果。"""
    sample_path = DATA_DIR / "sample_image.png"
    if not sample_path.exists():
        save_png(make_image_array(), sample_path)

    image = load_image(sample_path)
    cropped = crop(image, top=40, left=60, height=160, width=200)
    gray = to_grayscale(image)
    bright = adjust_brightness(image, delta=30)
    small = downscale(image, step=4)

    print("image.shape/dtype =", image.shape, image.dtype)
    print("image[0, 0] =", image[0, 0])
    print("crop.shape =", cropped.shape)
    print("flip.shape =", flip_horizontal(image).shape)
    print("gray.shape/dtype =", gray.shape, gray.dtype)
    print("channel_means =", channel_means(image).round(2))
    print("downscale.shape =", small.shape)

    save_png(cropped, EXPORTS_DIR / "crop.png")
    save_png(gray, EXPORTS_DIR / "gray.png")
    save_png(bright, EXPORTS_DIR / "bright.png")
    print("wrote", EXPORTS_DIR / "crop.png", EXPORTS_DIR / "gray.png", EXPORTS_DIR / "bright.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["baseline", "vectorized", "arrays", "broadcast", "image", "benchmark"],
    )
    args = parser.parse_args()

    if args.command == "baseline":
        run_baseline()
    elif args.command == "vectorized":
        run_vectorized()
    elif args.command == "arrays":
        run_arrays()
    elif args.command == "broadcast":
        run_broadcast()
    elif args.command == "image":
        run_image()
    else:
        benchmark()


if __name__ == "__main__":
    main()
