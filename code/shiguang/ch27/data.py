"""第 27 章教学样本：同型号键盘的历史挂牌/成交。

合成数据，只用于演示特征/标签、数据划分与过拟合；不是平台真实成交。
生成顺序固定：先抽挂牌价，再抽噪声，最后算成交价。
"""

from __future__ import annotations

import numpy as np

N_LISTINGS = 120
SEED = 42
PRICE_LOW = 180
PRICE_HIGH = 420
NOISE_SD = 12.0
BASE_RATIO = 0.85
PRICE_FLOOR = 30
PRICE_CEIL = 500


def make_listings(n: int = N_LISTINGS, seed: int = SEED) -> dict[str, np.ndarray]:
    """返回教学表的三个列：编号、挂牌价、成交价。"""
    if n <= 0:
        raise ValueError("n must be positive")
    rng = np.random.default_rng(seed)
    listed_price = rng.integers(PRICE_LOW, PRICE_HIGH + 1, size=n)
    noise = rng.normal(0.0, NOISE_SD, size=n)
    sold_price = np.rint(BASE_RATIO * listed_price + noise).astype(int)
    sold_price = np.clip(sold_price, PRICE_FLOOR, PRICE_CEIL)
    listing_id = np.array([f"K{index:04d}" for index in range(1, n + 1)])
    return {
        "listing_id": listing_id,
        "listed_price": listed_price,
        "sold_price": sold_price,
    }
