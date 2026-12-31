"""第 32 章无监督教学样本：合成买家 90 天行为表。

数据是代码内构造，不落盘；`generate_users()` 返回可见行为表与隐藏的
生成标签（只用于最后的构造检查，不进特征、不参与拟合/选 k/定阈值）。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SEED = 2032
N_USERS = 600
N_INJECTED = 12
N_NORMAL_EXTREME = 3

FEATURE_COLUMNS = (
    "orders_90d",
    "gmv_90d",
    "views_90d",
    "active_days_90d",
    "days_since_last_active",
    "return_rate",
    "category_count",
)

# 单位与设计范围；正文表 32.1 与 DATA_NOTES 共用这一份口径。
DATA_RANGES = {
    "orders_90d": (0, 200, "单", "90 天内成交订单数"),
    "gmv_90d": (0.0, 40000.0, "元", "90 天内成交金额"),
    "views_90d": (0, 800, "次", "90 天内商品详情浏览数"),
    "active_days_90d": (0, 90, "天", "90 天内有浏览或下单的天数"),
    "days_since_last_active": (0, 180, "天", "距窗口末最后一次活跃的天数"),
    "return_rate": (0.0, 1.0, "比例", "退货订单数 / 订单数；0 单记 0"),
    "category_count": (0, 4, "个", "90 天内浏览过的品类数；四类见案例圣经 §1"),
}

OUTLIER_TYPES = {
    1: "high_freq_high_return",
    2: "extreme_return",
    3: "contradictory",
}


@dataclass(frozen=True)
class DemoKMeans:
    """6 行二维手算小表；只用于演示 assign/update，不进 600 行指标。"""

    points: np.ndarray
    centers_init: np.ndarray


def demo_kmeans() -> DemoKMeans:
    """6 个点、2 个初始中心；一步即可收敛。"""
    points = np.array(
        [
            [1.0, 1.0],
            [2.0, 1.0],
            [1.0, 2.0],
            [8.0, 8.0],
            [9.0, 8.0],
            [8.0, 9.0],
        ]
    )
    centers = np.array([[1.0, 1.0], [9.0, 9.0]])
    return DemoKMeans(points=points, centers_init=centers)


def _fill_group(
    rng: np.random.Generator,
    n: int,
    group: int,
) -> dict[str, np.ndarray]:
    """按生成组抽 7 个行为特征；组只是生成装置，不是标准答案。"""
    if group == 0:  # 高频小件：订单多、客单价低、活跃天多
        orders = rng.integers(18, 46, n)
        aov = rng.normal(45.0, 12.0, n).clip(15.0, 90.0)
        gmv = orders * aov * rng.normal(1.0, 0.08, n).clip(0.85, 1.15)
        views = (orders * rng.uniform(4.0, 9.0, n)).round()
        active = rng.integers(25, 76, n)
        last = rng.integers(0, 8, n)
        ret = rng.beta(2.0, 18.0, n)
        cats = rng.integers(2, 5, n)
    elif group == 1:  # 低频高客单：订单少、客单价高
        orders = rng.integers(1, 6, n)
        aov = rng.normal(420.0, 120.0, n).clip(120.0, 900.0)
        gmv = orders * aov * rng.normal(1.0, 0.10, n).clip(0.85, 1.15)
        views = (orders * rng.uniform(8.0, 20.0, n)).round()
        active = rng.integers(3, 21, n)
        last = rng.integers(0, 30, n)
        ret = rng.beta(2.0, 30.0, n)
        cats = rng.integers(1, 3, n)
    elif group == 2:  # 新客/偶发：0–2 单，浏览过但还没形成习惯
        orders = rng.integers(0, 3, n)
        aov = rng.normal(90.0, 50.0, n).clip(10.0, 300.0)
        gmv = orders * aov
        views = rng.integers(2, 31, n)
        active = rng.integers(1, 10, n)
        last = rng.integers(0, 20, n)
        ret = np.where(orders > 0, rng.beta(1.0, 40.0, n), 0.0)
        cats = rng.integers(1, 5, n)
    else:  # 沉睡/流失：近 30–180 天未活跃；超过 90 天的 90 天内活动为 0
        orders = rng.integers(0, 4, n)
        aov = rng.normal(120.0, 60.0, n).clip(20.0, 400.0)
        views = rng.integers(0, 6, n)
        active = rng.integers(0, 6, n)
        last = rng.integers(30, 181, n)
        far = last > 90
        orders[far] = 0
        views[far] = 0
        active[far] = 0
        gmv = orders * aov
        ret = np.where(orders > 0, rng.beta(2.0, 25.0, n), 0.0)
        cats = rng.integers(0, 3, n)
        cats[far] = 0

    return {
        "orders_90d": orders.astype(int),
        "gmv_90d": np.round(gmv, 2),
        "views_90d": views.astype(int),
        "active_days_90d": active.astype(int),
        "days_since_last_active": last.astype(int),
        "return_rate": np.round(ret, 4),
        "category_count": cats.astype(int),
    }


def _inject_anomalies(
    rng: np.random.Generator,
    df: pd.DataFrame,
    truth: pd.DataFrame,
) -> None:
    """原地覆盖 12 个异常 + 3 个正常极端；总行数不变。"""
    picked = rng.choice(len(df), size=N_INJECTED + N_NORMAL_EXTREME, replace=False)
    anomaly_idx = picked[:N_INJECTED]
    extreme_idx = picked[N_INJECTED:]

    # 12 个注入异常：3 类 × 4 人。
    types = np.repeat([1, 2, 3], N_INJECTED // 3)
    for idx, typ in zip(anomaly_idx, types, strict=True):
        if typ == 1:  # 高频高退：单多、浏览少、退货率高
            orders = int(rng.integers(120, 201))
            aov = float(rng.uniform(30.0, 120.0))
            df.loc[idx, "orders_90d"] = orders
            df.loc[idx, "gmv_90d"] = round(orders * aov, 2)
            df.loc[idx, "views_90d"] = int(rng.integers(8, 41))
            df.loc[idx, "active_days_90d"] = int(rng.integers(30, 81))
            df.loc[idx, "days_since_last_active"] = int(rng.integers(0, 11))
            df.loc[idx, "return_rate"] = round(float(rng.uniform(0.70, 0.95)), 4)
            df.loc[idx, "category_count"] = int(rng.integers(1, 3))
        elif typ == 2:  # 极端退货：单不算最多，但退货率接近 1
            orders = int(rng.integers(20, 51))
            aov = float(rng.uniform(60.0, 260.0))
            df.loc[idx, "orders_90d"] = orders
            df.loc[idx, "gmv_90d"] = round(orders * aov, 2)
            df.loc[idx, "views_90d"] = int(rng.integers(30, 81))
            df.loc[idx, "active_days_90d"] = int(rng.integers(10, 31))
            df.loc[idx, "days_since_last_active"] = int(rng.integers(0, 21))
            df.loc[idx, "return_rate"] = round(float(rng.uniform(0.85, 0.98)), 4)
            df.loc[idx, "category_count"] = int(rng.integers(1, 3))
        else:  # 行为矛盾：单多，但活跃天极少、很久没来
            orders = int(rng.integers(60, 121))
            aov = float(rng.uniform(40.0, 150.0))
            df.loc[idx, "orders_90d"] = orders
            df.loc[idx, "gmv_90d"] = round(orders * aov, 2)
            df.loc[idx, "views_90d"] = int(rng.integers(0, 11))
            df.loc[idx, "active_days_90d"] = int(rng.integers(0, 3))
            df.loc[idx, "days_since_last_active"] = int(rng.integers(60, 90))
            df.loc[idx, "return_rate"] = round(float(rng.uniform(0.20, 0.50)), 4)
            df.loc[idx, "category_count"] = int(rng.integers(1, 3))

        truth.loc[idx, "is_injected_outlier"] = True
        truth.loc[idx, "outlier_type"] = OUTLIER_TYPES[typ]
        truth.loc[idx, "latent_group"] = -1

    # 3 个正常极端：高价值、低退货；距离也可能远，但不是异常。
    for idx in extreme_idx:
        orders = int(rng.integers(55, 81))
        aov = float(rng.uniform(200.0, 500.0))
        df.loc[idx, "orders_90d"] = orders
        df.loc[idx, "gmv_90d"] = round(orders * aov, 2)
        df.loc[idx, "views_90d"] = int(rng.integers(80, 241))
        df.loc[idx, "active_days_90d"] = int(rng.integers(45, 86))
        df.loc[idx, "days_since_last_active"] = int(rng.integers(0, 6))
        df.loc[idx, "return_rate"] = round(float(rng.uniform(0.02, 0.08)), 4)
        df.loc[idx, "category_count"] = int(rng.integers(3, 5))
        truth.loc[idx, "is_normal_extreme"] = True
        truth.loc[idx, "latent_group"] = -1


def generate_users(
    seed: int = SEED,
    n_users: int = N_USERS,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """生成 600 行买家行为表；返回 (可见表, 隐藏标签表)。

    可见表只有 `user_id` + 7 个行为特征；隐藏标签含生成组、注入异常类型
    与正常极端标记，调用方不得把它们拼进特征矩阵。
    """
    if n_users != N_USERS:
        raise ValueError(f"本章固定 {N_USERS} 行；改行数会破坏案例圣经 §6.12 口径")

    rng = np.random.default_rng(seed)
    group_sizes = [180, 120, 180, 120]
    groups = np.repeat(np.arange(4), group_sizes)
    rng.shuffle(groups)

    data: dict[str, np.ndarray] = {col: np.zeros(n_users, dtype=float) for col in FEATURE_COLUMNS}
    for g in range(4):
        mask = groups == g
        filled = _fill_group(rng, int(mask.sum()), g)
        for col in FEATURE_COLUMNS:
            data[col][mask] = filled[col]

    df = pd.DataFrame(data)
    df.insert(0, "user_id", [f"U{i:04d}" for i in range(1, n_users + 1)])

    truth = pd.DataFrame(
        {
            "user_id": df["user_id"],
            "latent_group": groups,
            "is_injected_outlier": False,
            "outlier_type": "none",
            "is_normal_extreme": False,
        }
    )
    _inject_anomalies(rng, df, truth)
    _validate(df, truth)
    return df, truth


def _validate(df: pd.DataFrame, truth: pd.DataFrame) -> None:
    """生成后自检；失败说明生成器写错了，不是数据问题。"""
    assert len(df) == N_USERS
    assert df["user_id"].is_unique
    assert list(df.columns) == ["user_id", *FEATURE_COLUMNS]
    assert not df.isna().any().any()
    for col, (lo, hi, _unit, _desc) in DATA_RANGES.items():
        assert df[col].between(lo, hi).all(), f"{col} 越界"
    assert int(truth["is_injected_outlier"].sum()) == N_INJECTED
    assert int(truth["is_normal_extreme"].sum()) == N_NORMAL_EXTREME
    zero = df["orders_90d"] == 0
    assert (df.loc[zero, "return_rate"] == 0).all()
    non_injected = ~truth["is_injected_outlier"]
    far = (df["days_since_last_active"] > 90) & non_injected
    quiet = df.loc[far, ["orders_90d", "views_90d", "active_days_90d"]]
    assert (quiet == 0).all().all(), "距最后活跃 >90 天的非注入行不能在 90 天内有活动"
