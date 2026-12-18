"""纯 Python 循环基线：和 NumPy 版本比较同一件事。"""

from __future__ import annotations

import time

from data import make_prices

THRESHOLD = 2000.0


def mean_and_outliers_loop(prices: list[float], threshold: float) -> tuple[float, int]:
    """用 Python 循环算均值，并数出大于阈值的价格个数。"""
    if not prices:
        raise ValueError("prices 不能为空")
    total = 0.0
    outliers = 0
    for price in prices:
        total += price
        if price > threshold:
            outliers += 1
    return total / len(prices), outliers


def run(n: int = 1_000_000, seed: int = 42) -> None:
    """生成合成价格，只对计算计时，打印均值、异常计数和耗时。"""
    prices = make_prices(n=n, seed=seed).tolist()
    start = time.perf_counter()
    mean, outliers = mean_and_outliers_loop(prices, THRESHOLD)
    seconds = time.perf_counter() - start
    print(f"baseline: n={n} mean={mean:.2f} outliers={outliers} seconds={seconds:.4f}")


if __name__ == "__main__":
    run()
