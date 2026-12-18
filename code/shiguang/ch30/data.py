"""第 30 章教学样本：复用案例圣经 §6.10 的 360 行干净键盘表。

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

CONDITIONS = ("八成新", "九成新", "全新")
SWITCH_TYPES = ("青轴", "红轴", "茶轴", "静音红轴")

USAGE_RANGES = {
    "全新": (0, 3),
    "九成新": (2, 24),
    "八成新": (12, 60),
}
CONDITION_BONUS = {"八成新": -12.0, "九成新": 0.0, "全新": 18.0}
SWITCH_BONUS = {"青轴": 0.0, "红轴": 5.0, "茶轴": 3.0, "静音红轴": 10.0}


def make_listings(seed: int = SEED, n_rows: int = N_ROWS) -> pd.DataFrame:
    """生成 360 行干净的同型号键盘挂牌表；固定生成顺序见模块 docstring。"""
    if n_rows != N_ROWS:
        raise ValueError(f"本章样本固定为 {N_ROWS} 行，收到 {n_rows}")

    rng = np.random.default_rng(seed)

    # 1. 时间：18 个自然月内的随机上架日；不是订单 created_at。
    day_span = (END_DATE - START_DATE).days + 1
    offsets = rng.integers(0, day_span, size=n_rows)
    dates = START_DATE + pd.to_timedelta(offsets, unit="D")

    # 2. 挂牌价：150–500 元；本章不注入异常值。
    listed_price = rng.integers(150, 501, size=n_rows).astype(int)

    # 3. 成色、轴体、配件。
    condition = rng.choice(CONDITIONS, size=n_rows, p=[0.25, 0.50, 0.25])
    switch_type = rng.choice(SWITCH_TYPES, size=n_rows, p=[0.35, 0.30, 0.25, 0.10])
    has_box = rng.choice(("是", "否"), size=n_rows, p=[0.60, 0.40])

    # 4. 使用月数：按成色分档；不注入缺失/异常。
    usage = np.empty(n_rows, dtype=float)
    for i, value in enumerate(condition):
        lo, hi = USAGE_RANGES[str(value)]
        usage[i] = float(rng.integers(lo, hi + 1))

    # 5. 成交价：与第 28 章 §6.9 同一生成式；参数是教学参数，不是平台规则。
    months = offsets / 30.44
    noise = rng.normal(0, 12, size=n_rows)
    sold_price = np.empty(n_rows, dtype=int)
    for i in range(n_rows):
        value = 0.85 * listed_price[i]
        value += CONDITION_BONUS[str(condition[i])]
        value += SWITCH_BONUS[str(switch_type[i])]
        value += 8.0 if has_box[i] == "是" else 0.0
        value += -0.4 * usage[i] - 0.6 * months[i] + noise[i]
        sold_price[i] = int(np.clip(round(value), 30, 500))

    # 6. 标题：不依赖分词的短文本；本章指标不使用 title，只保留表结构一致。
    titles: list[str] = []
    for i in range(n_rows):
        keys = (61, 68, 87, 104)[i % 4]
        parts = [f"{condition[i]}{switch_type[i]}{keys}键机械键盘"]
        if has_box[i] == "是" and rng.random() < 0.8:
            parts.append("箱说齐全")
        if rng.random() < 0.15:
            parts.append("限量配色")
        if rng.random() < 0.10:
            parts.append("键帽")
        titles.append(" ".join(parts))

    rows: list[dict[str, object]] = []
    for i in range(n_rows):
        rows.append(
            {
                "listing_id": f"E{i + 1:04d}",
                "listed_price": int(listed_price[i]),
                "sold_price": int(sold_price[i]),
                "condition": str(condition[i]),
                "usage_months": float(usage[i]),
                "switch_type": str(switch_type[i]),
                "has_box": str(has_box[i]),
                "title": titles[i],
                "listed_at": dates[i].strftime("%Y-%m-%d"),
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


def demo_linear() -> pd.DataFrame:
    """3 行线性回归小表：ŷ=2x+1 时残差为 0、0、1。"""
    return pd.DataFrame(
        {
            "x": [1.0, 2.0, 3.0],
            "y": [3.0, 5.0, 8.0],
            "pred": [3.0, 5.0, 7.0],
        }
    )


def demo_logistic() -> pd.DataFrame:
    """3 行逻辑回归小表：z=-1/0/1，y=0/0/1。"""
    return pd.DataFrame(
        {
            "z": [-1.0, 0.0, 1.0],
            "y": [0.0, 0.0, 1.0],
        }
    )
