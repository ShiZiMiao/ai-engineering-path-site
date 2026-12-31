"""b03 合成推荐演示数据：运行时生成，不落盘为已登记数据集。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
固定内部 seed=5101；用户与商品各几十到一百、事件千级；ID 用泛化顺序编号
（U001.. / P001.. / E000001..），不使用已登记教学集的 ID 前缀。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 5101
N_USERS = 80
N_ITEMS = 60
N_CATEGORIES = 6
N_DAYS = 14
TRAIN_DAYS = 9
N_NEW_ITEMS = 10
EXPOSURES_PER_USER_DAY = 3
PRICE_BANDS = 3


@dataclass(frozen=True)
class DemoData:
    """合成演示数据包；events 是曝光-点击事件列表，users/items 是属性表。"""

    events: list[dict[str, Any]]
    users: list[dict[str, Any]]
    items: list[dict[str, Any]]


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + float(np.exp(-value)))
    exp_value = float(np.exp(value))
    return exp_value / (1.0 + exp_value)


def generate(seed: int = GEN_SEED) -> DemoData:
    """运行时生成小规模合成推荐数据；同一 seed 两次生成结果一致，不落盘。"""
    rng = np.random.default_rng(seed)

    category_base = np.tile(np.arange(N_CATEGORIES), N_ITEMS // N_CATEGORIES)
    item_category = rng.permutation(category_base)
    item_price_band = rng.integers(0, PRICE_BANDS, N_ITEMS)
    item_is_new = np.zeros(N_ITEMS, dtype=int)
    item_is_new[N_ITEMS - N_NEW_ITEMS :] = 1
    # 冷启动物品先验曝光少（模拟历史曝光不足的反馈回路）
    item_attention = np.where(item_is_new == 1, 0.12, rng.uniform(0.6, 1.4, N_ITEMS))

    user_pref_category = rng.integers(0, N_CATEGORIES, N_USERS)
    user_pref_price = rng.integers(0, PRICE_BANDS, N_USERS)
    user_activity = rng.uniform(0.6, 1.4, N_USERS)

    items: list[dict[str, Any]] = []
    for item_idx in range(N_ITEMS):
        items.append(
            {
                "item_id": f"P{item_idx + 1:03d}",
                "category": int(item_category[item_idx]),
                "price_band": int(item_price_band[item_idx]),
                "is_new": int(item_is_new[item_idx]),
                "attention": float(round(float(item_attention[item_idx]), 4)),
            }
        )

    users: list[dict[str, Any]] = []
    for user_idx in range(N_USERS):
        users.append(
            {
                "user_id": f"U{user_idx + 1:03d}",
                "preferred_category": int(user_pref_category[user_idx]),
                "preferred_price_band": int(user_pref_price[user_idx]),
                "activity": float(round(float(user_activity[user_idx]), 4)),
            }
        )

    events: list[dict[str, Any]] = []
    event_seq = 0
    for day in range(N_DAYS):
        split = "train" if day < TRAIN_DAYS else "val"
        for user_idx in range(N_USERS):
            weights = item_attention * (1.0 + 0.8 * (item_category == user_pref_category[user_idx]))
            weights = weights / weights.sum()
            chosen = rng.choice(N_ITEMS, size=EXPOSURES_PER_USER_DAY, replace=False, p=weights)
            for position, item_idx in enumerate(chosen, start=1):
                logit = (
                    -2.0
                    + 1.3 * float(item_category[item_idx] == user_pref_category[user_idx])
                    + 0.6 * float(item_price_band[item_idx] == user_pref_price[user_idx])
                    + 0.5 * float(item_attention[item_idx])
                    - 0.30 * position
                )
                clicked = int(rng.random() < _sigmoid(logit))
                event_seq += 1
                events.append(
                    {
                        "event_id": f"E{event_seq:06d}",
                        "user_id": f"U{user_idx + 1:03d}",
                        "item_id": f"P{int(item_idx) + 1:03d}",
                        "category": int(item_category[item_idx]),
                        "price_band": int(item_price_band[item_idx]),
                        "is_new": int(item_is_new[item_idx]),
                        "day": day + 1,
                        "position": position,
                        "clicked": clicked,
                        "split": split,
                    }
                )

    return DemoData(events=events, users=users, items=items)


if __name__ == "__main__":
    demo = generate()
    clicks = sum(int(row["clicked"]) for row in demo.events)
    print({"events": len(demo.events), "clicks": clicks, "users": len(demo.users), "items": len(demo.items)})
