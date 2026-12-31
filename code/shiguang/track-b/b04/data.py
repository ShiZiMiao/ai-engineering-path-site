"""b04 合成特征事件与延迟标签：运行时生成，不落盘为已登记数据集。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
固定内部 seed=5201；用户/商品各几十、事件千级；ID 用泛化顺序编号
（U001.. / P001.. / E000001.. / S000001..），不使用已登记教学集的 ID 前缀。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 5201
N_USERS = 60
N_ITEMS = 40
N_DAYS = 5
DAY_SECONDS = 86400
HORIZON_SECONDS = N_DAYS * DAY_SECONDS
SAMPLES_PER_USER = 12


@dataclass(frozen=True)
class DemoData:
    """合成演示数据包；events 是行为事件，samples 是带延迟标签的预测样本。"""

    events: list[dict[str, Any]]
    samples: list[dict[str, Any]]


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + float(np.exp(-value)))
    exp_value = float(np.exp(value))
    return exp_value / (1.0 + exp_value)


def generate(seed: int = GEN_SEED) -> DemoData:
    """运行时生成小规模合成事件日志与延迟标签；同一 seed 两次生成结果一致，不落盘。"""
    rng = np.random.default_rng(seed)

    user_affinity = rng.normal(0.0, 0.6, N_USERS)
    item_affinity = rng.normal(0.0, 0.7, N_ITEMS)
    item_logits = item_affinity - item_affinity.max()
    item_probs = np.exp(item_logits) / np.exp(item_logits).sum()

    events: list[dict[str, Any]] = []
    for user_idx in range(N_USERS):
        user_id = f"U{user_idx + 1:03d}"
        # 活跃度与用户偏好同向：活跃用户的近期点击特征更能预测标签
        n_events = max(5, int(round(16 + 6 * float(user_affinity[user_idx]))))
        times = np.sort(rng.uniform(0.0, float(HORIZON_SECONDS), n_events))
        for t in times:
            item_idx = int(rng.choice(N_ITEMS, p=item_probs))
            event_type = "click" if rng.random() < 0.75 else "view"
            events.append(
                {
                    "user_id": user_id,
                    "item_id": f"P{item_idx + 1:03d}",
                    "event_type": event_type,
                    "event_time": int(round(float(t))),
                }
            )
    events.sort(key=lambda row: (row["event_time"], row["user_id"], row["item_id"], row["event_type"]))
    for idx, event in enumerate(events, start=1):
        event["event_id"] = f"E{idx:06d}"

    samples: list[dict[str, Any]] = []
    base_times = np.linspace(HORIZON_SECONDS * 0.15, HORIZON_SECONDS * 0.95, SAMPLES_PER_USER)
    for user_idx in range(N_USERS):
        user_id = f"U{user_idx + 1:03d}"
        jitter = rng.uniform(-1800.0, 1800.0, SAMPLES_PER_USER)
        for k in range(SAMPLES_PER_USER):
            sample_time = int(round(float(base_times[k] + jitter[k])))
            item_idx = int(rng.choice(N_ITEMS, p=item_probs))
            logit = -1.0 + float(user_affinity[user_idx]) + float(item_affinity[item_idx]) + float(rng.normal(0.0, 0.3))
            label = 1 if rng.random() < _sigmoid(logit) else 0
            # 标签延迟回填 1–8 小时（跨过当天的样本时点）
            delay = int(rng.integers(1, 9)) * 3600
            samples.append(
                {
                    "user_id": user_id,
                    "item_id": f"P{item_idx + 1:03d}",
                    "sample_time": sample_time,
                    "label": label,
                    "label_time": sample_time + delay,
                }
            )
    samples.sort(key=lambda row: (row["sample_time"], row["user_id"], row["item_id"]))
    for idx, sample in enumerate(samples, start=1):
        sample["sample_id"] = f"S{idx:06d}"

    return DemoData(events=events, samples=samples)
