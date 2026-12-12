"""向量化版本：同样的均值/异常计数，用整块数组运算完成。"""

from __future__ import annotations

import time

import numpy as np

from baseline import THRESHOLD, mean_and_outliers_loop
from data import make_prices


def mean_and_outliers(prices: np.ndarray, threshold: float) -> tuple[float, int]:
    """用 NumPy 聚合和布尔掩码算均值、数异常值。"""
    if prices.size == 0:
        raise ValueError("prices 不能为空")
    return float(prices.mean()), int(np.count_nonzero(prices > threshold))


def apply_discount(prices: np.ndarray, rate: float) -> np.ndarray:
    """整块打折：rate=0.1 表示减 10%。"""
    if not 0 <= rate <= 1:
        raise ValueError("rate 必须在 0 到 1 之间")
    return prices * (1.0 - rate)


def clip_prices(prices: np.ndarray, low: float, high: float) -> np.ndarray:
    """把价格限制在 [low, high] 内。"""
    if low > high:
        raise ValueError("low 不能大于 high")
    return np.clip(prices, low, high)


def where_demo(prices: np.ndarray, threshold: float = THRESHOLD) -> np.ndarray:
    """演示 np.where：高于阈值的打八折，其余不变。"""
    return np.where(prices > threshold, prices * 0.8, prices)


def run(n: int = 1_000_000, seed: int = 42) -> None:
    """打印 NumPy 版结果、与循环版的一致性、以及本机耗时。"""
    prices = make_prices(n=n, seed=seed)

    start = time.perf_counter()
    mean, outliers = mean_and_outliers(prices, THRESHOLD)
    seconds = time.perf_counter() - start

    loop_mean, loop_outliers = mean_and_outliers_loop(prices.tolist(), THRESHOLD)
    print(f"vectorized: n={n} mean={mean:.2f} outliers={outliers} seconds={seconds:.4f}")
    print(f"same_result={np.isclose(mean, loop_mean)} outliers_equal={outliers == loop_outliers}")


if __name__ == "__main__":
    run()
