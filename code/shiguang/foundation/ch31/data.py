"""第 31 章教学样本：复用案例圣经 §6.10 的 360 行干净键盘表。

数据为合成教学数据，不是拾光集市真实成交，也不代表平台规模。
固定生成顺序与 seed，运行时生成，不落盘；详见 docs/case-shiguang.md §6.10。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 2029
N_ROWS = 360
START_DATE = pd.Timestamp("2024-01-01")
END_DATE = pd.Timestamp("2025-06-30")
DEEP_DISCOUNT_RATIO = 0.80
TOY_SEED = 31

CONDITIONS = ("八成新", "九成新", "全新")
SWITCH_TYPES = ("青轴", "红轴", "茶轴", "静音红轴")

USAGE_RANGES = {
    "全新": (0, 3),
    "九成新": (2, 24),
    "八成新": (12, 60),
}
CONDITION_BONUS = {"八成新": -12.0, "九成新": 0.0, "全新": 18.0}
SWITCH_BONUS = {"青轴": 0.0, "红轴": 5.0, "茶轴": 3.0, "静音红轴": 10.0}


def _generate(seed: int = SEED) -> dict[str, object]:
    """按固定顺序生成数组；返回原始成交价，供 clip 统计。"""
    rng = np.random.default_rng(seed)

    # 1. 时间：18 个自然月内的随机上架日；不是订单 created_at。
    day_span = (END_DATE - START_DATE).days + 1
    offsets = rng.integers(0, day_span, size=N_ROWS)
    dates = START_DATE + pd.to_timedelta(offsets, unit="D")

    # 2. 挂牌价：150–500 元；本章不注入异常值。
    listed_price = rng.integers(150, 501, size=N_ROWS).astype(int)

    # 3. 成色、轴体、配件。
    condition = rng.choice(CONDITIONS, size=N_ROWS, p=[0.25, 0.50, 0.25])
    switch_type = rng.choice(SWITCH_TYPES, size=N_ROWS, p=[0.35, 0.30, 0.25, 0.10])
    has_box = rng.choice(("是", "否"), size=N_ROWS, p=[0.60, 0.40])

    # 4. 使用月数：按成色分档；不注入缺失/异常。
    usage = np.empty(N_ROWS, dtype=float)
    for i, value in enumerate(condition):
        lo, hi = USAGE_RANGES[str(value)]
        usage[i] = float(rng.integers(lo, hi + 1))

    # 5. 成交价：与第 28 章 §6.9 同一生成式；参数是教学参数，不是平台规则。
    months = offsets / 30.44
    noise = rng.normal(0, 12, size=N_ROWS)
    raw_sold = np.empty(N_ROWS, dtype=float)
    sold_price = np.empty(N_ROWS, dtype=int)
    for i in range(N_ROWS):
        value = 0.85 * listed_price[i]
        value += CONDITION_BONUS[str(condition[i])]
        value += SWITCH_BONUS[str(switch_type[i])]
        value += 8.0 if has_box[i] == "是" else 0.0
        value += -0.4 * usage[i] - 0.6 * months[i] + noise[i]
        raw_sold[i] = value
        sold_price[i] = int(np.clip(round(value), 30, 500))

    # 6. 标题：不依赖分词的短文本；本章指标不使用 title，只保留表结构一致。
    titles: list[str] = []
    for i in range(N_ROWS):
        keys = (61, 68, 87, 104)[i % 4]
        parts = [f"{condition[i]}{switch_type[i]}{keys}键机械键盘"]
        if has_box[i] == "是" and rng.random() < 0.8:
            parts.append("箱说齐全")
        if rng.random() < 0.15:
            parts.append("限量配色")
        if rng.random() < 0.10:
            parts.append("键帽")
        titles.append(" ".join(parts))

    return {
        "dates": dates,
        "listed_price": listed_price,
        "condition": condition,
        "switch_type": switch_type,
        "has_box": has_box,
        "usage": usage,
        "raw_sold": raw_sold,
        "sold_price": sold_price,
        "titles": titles,
    }


def make_listings(seed: int = SEED) -> pd.DataFrame:
    """生成 360 行干净的同型号键盘挂牌表；固定生成顺序见模块 docstring。"""
    parts = _generate(seed)
    rows: list[dict[str, object]] = []
    for i in range(N_ROWS):
        rows.append(
            {
                "listing_id": f"E{i + 1:04d}",
                "listed_price": int(parts["listed_price"][i]),
                "sold_price": int(parts["sold_price"][i]),
                "condition": str(parts["condition"][i]),
                "usage_months": float(parts["usage"][i]),
                "switch_type": str(parts["switch_type"][i]),
                "has_box": str(parts["has_box"][i]),
                "title": str(parts["titles"][i]),
                "listed_at": pd.Timestamp(parts["dates"][i]).strftime("%Y-%m-%d"),
            }
        )
    return pd.DataFrame(rows)


def make_dataset(seed: int = SEED) -> pd.DataFrame:
    """返回含派生分类标签的副本；原始 9 字段不变，标签不写回原始表。"""
    df = make_listings(seed=seed)
    df["is_deep_discount"] = (df["sold_price"] / df["listed_price"] < DEEP_DISCOUNT_RATIO).astype(
        int
    )
    return df


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """按日期排序后切 60/20/20；返回 df/train/val/test。"""
    df = make_dataset().sort_values("listed_at").reset_index(drop=True)
    n = len(df)
    n_train = int(round(n * 0.6))
    n_val = int(round(n * 0.2))
    train = df.iloc[:n_train].copy()
    val = df.iloc[n_train : n_train + n_val].copy()
    test = df.iloc[n_train + n_val :].copy()
    return df, train, val, test


def clip_stats(seed: int = SEED) -> dict[str, int]:
    """返回成交价在 30/500 处被截断的行数；等于边界不算截断。"""
    parts = _generate(seed)
    raw = np.asarray(parts["raw_sold"], dtype=float)
    rounded = np.round(raw)
    clipped = np.clip(rounded, 30.0, 500.0)
    return {
        "clip_hits": int(np.sum(clipped != rounded)),
        "at_floor": int(np.sum(clipped > rounded)),
        "at_ceiling": int(np.sum(clipped < rounded)),
    }


def demo_table() -> pd.DataFrame:
    """6 行构造小表：同一刀切出纯分类叶与低方差回归叶。"""
    return pd.DataFrame(
        {
            "usage_months": [4, 6, 9, 12, 18, 24],
            "sold_price": [300, 290, 280, 220, 200, 180],
            "is_deep_discount": [0, 0, 0, 1, 1, 1],
        }
    )


def make_toy_interaction(seed: int = TOY_SEED, n: int = 120) -> tuple[np.ndarray, np.ndarray]:
    """二维 XOR 构造示意：正类在两个对角象限，线性边界分不开。"""
    rng = np.random.default_rng(seed)
    x = rng.uniform(-1.0, 1.0, size=(n, 2))
    y = (x[:, 0] * x[:, 1] > 0.0).astype(int)
    return x, y
