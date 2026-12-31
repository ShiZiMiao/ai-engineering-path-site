"""b05 合成曝光日志、行为序列与多标签数据：运行时生成，不落盘为已登记数据集。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 seed=5301；用户/商品各几十、曝光事件千级；ID 用泛化顺序编号
（U001.. / P001.. / X000001.. / H000001..），不使用已登记教学集的 ID 前缀。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 5301
N_USERS = 60
N_ITEMS = 40
N_CATEGORIES = 5
N_DAYS = 7
TRAIN_DAYS = 5
DAY_SECONDS = 86400
HORIZON_SECONDS = N_DAYS * DAY_SECONDS
TRAIN_CUTOFF = TRAIN_DAYS * DAY_SECONDS
EXPOSURES_PER_USER_DAY = 4
MAX_DWELL_SECONDS = 1800.0


@dataclass(frozen=True)
class DemoData:
    """合成演示数据包：用户、商品、曝光日志（含多标签）与行为事件。"""

    users: list[dict[str, Any]]
    items: list[dict[str, Any]]
    exposures: list[dict[str, Any]]
    behaviors: list[dict[str, Any]]


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + float(np.exp(-value)))
    exp_value = float(np.exp(value))
    return exp_value / (1.0 + exp_value)


def build_index(demo: DemoData) -> dict[str, Any]:
    """把实体 ID 映射成连续下标，供各模型共用。"""
    user_ids = [str(row["user_id"]) for row in demo.users]
    item_ids = [str(row["item_id"]) for row in demo.items]
    return {
        "user_ids": user_ids,
        "item_ids": item_ids,
        "user_map": {uid: i for i, uid in enumerate(user_ids)},
        "item_map": {iid: i for i, iid in enumerate(item_ids)},
        "category_by_item": {str(row["item_id"]): int(row["category"]) for row in demo.items},
        "item_categories": [int(row["category"]) for row in demo.items],
        "popularity_by_item": {str(row["item_id"]): float(row["popularity"]) for row in demo.items},
    }


def generate(seed: int = GEN_SEED) -> DemoData:
    """运行时生成小规模合成曝光/行为日志；同一 seed 两次生成结果一致，不落盘。"""
    rng = np.random.default_rng(seed)

    base_categories = np.tile(np.arange(N_CATEGORIES), N_ITEMS // N_CATEGORIES + 1)[:N_ITEMS]
    item_categories = rng.permutation(base_categories)
    item_quality = rng.normal(0.0, 0.6, N_ITEMS)
    raw_popularity = rng.lognormal(0.0, 0.7, N_ITEMS)
    popularity = raw_popularity / raw_popularity.sum()

    items: list[dict[str, Any]] = []
    for item_idx in range(N_ITEMS):
        items.append(
            {
                "item_id": f"P{item_idx + 1:03d}",
                "category": int(item_categories[item_idx]),
                "quality": round(float(item_quality[item_idx]), 4),
                "popularity": round(float(popularity[item_idx]), 6),
            }
        )

    user_pref = rng.integers(0, N_CATEGORIES, N_USERS)
    user_affinity = rng.normal(0.0, 0.5, N_USERS)
    users: list[dict[str, Any]] = []
    for user_idx in range(N_USERS):
        users.append(
            {
                "user_id": f"U{user_idx + 1:03d}",
                "pref_category": int(user_pref[user_idx]),
                "affinity": round(float(user_affinity[user_idx]), 4),
            }
        )

    exposures: list[dict[str, Any]] = []
    for user_idx in range(N_USERS):
        user_id = f"U{user_idx + 1:03d}"
        pref = int(user_pref[user_idx])
        base_logits = np.log(popularity + 1e-9) + 0.9 * (item_categories == pref) + 0.4 * item_quality
        probs = np.exp(base_logits - base_logits.max())
        probs = probs / probs.sum()
        for day in range(N_DAYS):
            seen: set[int] = set()
            times = np.sort(
                rng.uniform(
                    day * DAY_SECONDS + 600.0,
                    (day + 1) * DAY_SECONDS - 600.0,
                    EXPOSURES_PER_USER_DAY,
                )
            )
            for slot, raw_time in enumerate(times):
                weights = probs.copy()
                for chosen in seen:
                    weights[chosen] = 0.0
                if float(weights.sum()) <= 0.0:
                    weights = probs.copy()
                weights = weights / weights.sum()
                item_idx = int(rng.choice(N_ITEMS, p=weights))
                seen.add(item_idx)
                position = slot + 1
                exposure_time = int(round(float(raw_time)))
                split = "train" if exposure_time < TRAIN_CUTOFF else "val"
                pref_match = 1.0 if int(item_categories[item_idx]) == pref else 0.0
                click_logit = (
                    -1.5
                    + 0.8 * float(user_affinity[user_idx])
                    + 0.8 * float(item_quality[item_idx])
                    + 1.0 * pref_match
                    - 0.35 * (position - 1)
                    + float(rng.normal(0.0, 0.3))
                )
                clicked = 1 if rng.random() < _sigmoid(click_logit) else 0
                if clicked == 1:
                    dwell = float(
                        np.clip(
                            rng.lognormal(
                                3.2 + 0.3 * float(item_quality[item_idx]) + 0.4 * pref_match,
                                0.5,
                            ),
                            5.0,
                            MAX_DWELL_SECONDS,
                        )
                    )
                    convert_logit = (
                        -1.5
                        + 0.8 * float(item_quality[item_idx])
                        + 0.7 * pref_match
                        + 0.4 * float(user_affinity[user_idx])
                        + float(rng.normal(0.0, 0.3))
                    )
                    converted_true = 1 if rng.random() < _sigmoid(convert_logit) else 0
                    delay = int(rng.integers(1, 25)) * 3600
                    convert_time = exposure_time + delay
                    # 训练样本只认 train 切点时已到达的转化标签；val 样本认观测终点已到达的标签；另加 10% 模拟缺失。
                    label_horizon = TRAIN_CUTOFF if split == "train" else HORIZON_SECONDS
                    if convert_time > label_horizon or rng.random() < 0.10:
                        converted = None
                        convert_known = 0
                        convert_time_out = None
                    else:
                        converted = converted_true
                        convert_known = 1
                        convert_time_out = convert_time
                    convert_delay = delay
                else:
                    dwell = 0.0
                    converted = 0
                    convert_known = 1
                    convert_delay = 0
                    convert_time_out = None
                exposures.append(
                    {
                        "user_id": user_id,
                        "item_id": f"P{item_idx + 1:03d}",
                        "exposure_time": exposure_time,
                        "position": position,
                        "clicked": clicked,
                        "converted": converted,
                        "convert_known": convert_known,
                        "convert_delay_seconds": convert_delay,
                        "convert_time": convert_time_out,
                        "dwell_seconds": round(dwell, 3),
                        "split": split,
                    }
                )

    exposures.sort(key=lambda row: (row["exposure_time"], row["user_id"], row["item_id"]))
    for idx, row in enumerate(exposures, start=1):
        row["exposure_id"] = f"X{idx:06d}"

    behaviors: list[dict[str, Any]] = []
    for row in exposures:
        if row["clicked"] == 1:
            lag = int(rng.integers(5, 120))
            behaviors.append(
                {
                    "user_id": row["user_id"],
                    "item_id": row["item_id"],
                    "event_time": int(row["exposure_time"]) + lag,
                    "event_type": "click",
                }
            )
    behaviors.sort(key=lambda row: (row["event_time"], row["user_id"], row["item_id"]))
    for idx, row in enumerate(behaviors, start=1):
        row["event_id"] = f"H{idx:06d}"

    return DemoData(users=users, items=items, exposures=exposures, behaviors=behaviors)
