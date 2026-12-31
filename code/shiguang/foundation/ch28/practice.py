"""第 28 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

填完一个，去掉 tests/test_practice.py 里对应测试的 skip 再跑。
"""

from __future__ import annotations

import pandas as pd


def todo_clean_aliases(df: pd.DataFrame) -> pd.DataFrame:
    """必做 3：统一成色/配件别名与轴体空格，不猜缺失。"""
    raise NotImplementedError("TODO: 归一化 condition/has_box/switch_type")


def todo_missing_report(df: pd.DataFrame) -> dict[str, int]:
    """必做 3：返回每列缺失数与总缺失行数。"""
    raise NotImplementedError("TODO: 用 isna 统计")


def todo_encode_condition(series: pd.Series) -> pd.Series:
    """必做 4：把成色按 八成新=0、九成新=1、全新=2 编码。"""
    raise NotImplementedError("TODO: 用 mapping，不要用 LabelEncoder")


def todo_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """必做 4：从 listed_at 生成 month/weekday/days_since_start。"""
    raise NotImplementedError("TODO: 先解析日期，再取 .dt")


def todo_text_features(df: pd.DataFrame) -> pd.DataFrame:
    """必做 4：生成 title_len 与至少两个关键词标志列。"""
    raise NotImplementedError("TODO: 用 str.len / str.contains")


def todo_check_split(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame) -> bool:
    """必做 5：检查三集不重叠且时间有序。"""
    raise NotImplementedError("TODO: 用 index 集合与日期比较")


def todo_lag_feature(df: pd.DataFrame, window: int = 30) -> pd.DataFrame:
    """L3 挑战 1：先按天聚合，再 shift(1)，做过去 window 天的同轴体均价。

    用 pandas `rolling(f"{window}D", min_periods=5)` 默认右闭窗口；窗口左端点不包含。
    """
    raise NotImplementedError("TODO: 按天聚合 + shift(1) + rolling('30D')")


def todo_simple_agreement(a: pd.Series, b: pd.Series) -> float:
    """L3 挑战 3：两位标注员的简单一致率。"""
    raise NotImplementedError("TODO: 相同数 / 有效标注数")


def todo_target_leak_check(df: pd.DataFrame) -> list[str]:
    """L3 挑战 4：列出至少 3 个可能目标泄漏的字段/派生列。"""
    raise NotImplementedError("TODO: 想“预测时拿不到”的字段")
