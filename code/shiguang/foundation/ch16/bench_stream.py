"""第 16 章：比较列表版与流式版读 10 万行 CSV 的内存与耗时。"""

import csv
import sys
import tempfile
import time
import tracemalloc
from collections.abc import Callable
from pathlib import Path

from report import FIELDS, filter_rows, iter_filtered, iter_rows, load_rows, summarize

LIMIT = 200.0


def write_big_csv(path: Path, rows: int) -> None:
    """生成合成数据：价格 1–500 循环，40% 不超过 200。"""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for index in range(1, rows + 1):
            writer.writerow(
                {
                    "item_id": f"SP{index:06d}",
                    "title": f"教学商品 {index}",
                    "price": f"{(index - 1) % 500 + 1}元",
                    "condition": "九成新",
                    "category": "数码",
                }
            )


def measure(
    action: Callable[[], tuple[int, float]],
) -> tuple[tuple[int, float], float, float]:
    """返回 (摘要, 耗时毫秒, 峰值 MB)。"""
    tracemalloc.start()
    started = time.perf_counter()
    result = action()
    elapsed_ms = (time.perf_counter() - started) * 1000
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, elapsed_ms, peak / 1024 / 1024


def list_report(path: Path) -> tuple[int, float]:
    """列表版：整表读入，再筛选、汇总。"""
    return summarize(filter_rows(load_rows(path), LIMIT))


def stream_report(path: Path) -> tuple[int, float]:
    """流式版：逐行读入，边筛边汇总。"""
    return summarize(iter_filtered(iter_rows(path), LIMIT))


def main() -> None:
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "products_big.csv"
        write_big_csv(path, rows)
        list_result, list_ms, list_peak = measure(lambda: list_report(path))
        stream_result, stream_ms, stream_peak = measure(lambda: stream_report(path))
        print(f"行数：{rows}")
        print(
            f"列表版：{list_result[0]} 件，均价 {list_result[1]:.2f} 元；"
            f"峰值 {list_peak:.1f} MB；耗时 {list_ms:.0f} ms"
        )
        print(
            f"流式版：{stream_result[0]} 件，均价 {stream_result[1]:.2f} 元；"
            f"峰值 {stream_peak:.1f} MB；耗时 {stream_ms:.0f} ms"
        )


if __name__ == "__main__":
    main()
