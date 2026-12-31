"""b08 序列行为信号：事件序列的滑窗计数、突发性、事件间隔与动作转移。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
只用事件序列上的统计特征；不实现 RNN/LSTM/Transformer，深度序列模型只作边界回链基础册。
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np

BURST_WINDOW_MIN = 10.0
OBSERVATION_WINDOW_MIN = 720.0
DEFAULT_GAP_MIN = 60.0


def max_events_in_window(timestamps: list[float], window: float = BURST_WINDOW_MIN) -> int:
    """任意长度为 window 的滑动窗口里最多有多少事件（双指针，时间戳可乱序传入）。"""
    ordered = sorted(float(value) for value in timestamps)
    best = 0
    left = 0
    for right in range(len(ordered)):
        while ordered[right] - ordered[left] > window:
            left += 1
        best = max(best, right - left + 1)
    return best


def default_features() -> dict[str, float]:
    """账户没有事件时的安全默认值（不建议作为业务口径，只防除零）。"""
    return {
        "events_10m": 0.0,
        "burst_ratio": 1.0,
        "median_gap_min": DEFAULT_GAP_MIN,
        "action_switch_ratio": 0.0,
    }


def sequence_features(events: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """按账户聚合事件序列特征：滑窗计数、突发比、事件间隔中位数、动作转移比例。

    突发比 = 某个 10 分钟滑窗里的最大事件数 ÷ 该账户按整个 720 分钟观察窗折算的每 10 分钟平均事件数
    （平均低于 1 时取 1，避免事件很少的账户被放大成极高突发比）。
    """
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        grouped[str(event["account_id"])].append(event)
    result: dict[str, dict[str, float]] = {}
    for account_id in sorted(grouped):
        items = sorted(grouped[account_id], key=lambda row: (float(row["timestamp_min"]), str(row["event_id"])))
        stamps = [float(row["timestamp_min"]) for row in items]
        count = len(stamps)
        if count == 0:
            result[account_id] = default_features()
            continue
        events_10m = float(max_events_in_window(stamps, BURST_WINDOW_MIN))
        avg_10m = max(count * BURST_WINDOW_MIN / OBSERVATION_WINDOW_MIN, 1.0)
        burst_ratio = events_10m / avg_10m
        gaps = [stamps[index + 1] - stamps[index] for index in range(count - 1)]
        median_gap = float(np.median(gaps)) if gaps else DEFAULT_GAP_MIN
        switches = sum(1 for index in range(count - 1) if items[index]["action"] != items[index + 1]["action"])
        switch_ratio = switches / (count - 1) if count > 1 else 0.0
        result[account_id] = {
            "events_10m": events_10m,
            "burst_ratio": round(float(burst_ratio), 6),
            "median_gap_min": round(float(median_gap), 6),
            "action_switch_ratio": round(float(switch_ratio), 6),
        }
    return result
