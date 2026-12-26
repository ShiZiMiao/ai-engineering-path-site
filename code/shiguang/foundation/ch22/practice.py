"""第 22 章练习起点：4 个 TODO，填完一个就去掉对应测试的 skip。"""

from __future__ import annotations

import pandas as pd


def mean_and_median(values: pd.Series) -> tuple[float, float]:
    """返回 (均值, 中位数)；忽略缺失值。"""
    # TODO: 用 pandas 计算；不要手写循环
    raise NotImplementedError


def iqr_flags(values: pd.Series) -> pd.Series:
    """用 1.5×IQR 规则返回布尔 Series；上限/下限之外的为 True。"""
    # TODO: 先算 Q1/Q3/IQR，再比较；保持原索引
    raise NotImplementedError


def correlation(lines: pd.DataFrame) -> float:
    """输入 amount_lines(lines) 的 39 行；返回 quantity 与 unit_price 的 Pearson r。"""
    # TODO: 先筛已完成且金额完整，再用 Series.corr；不要自己写协方差公式
    raise NotImplementedError


def gmv_share(lines: pd.DataFrame, category: str) -> float:
    """返回某品类 GMV 占全部已完成金额的比例；分母是 8060。"""
    # TODO: 先筛已完成且 amount 非空，再按品类求和
    raise NotImplementedError
