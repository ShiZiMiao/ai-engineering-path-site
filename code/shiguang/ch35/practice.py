"""第 35 章练习：3 个必做 TODO；填完一个，去掉对应测试的 skip。"""

from __future__ import annotations

import numpy as np
import pandas as pd


def price_gap_ratio(listed_price: object, reference_price: float) -> float:
    """TODO 1：T2 价差特征。

    返回 `listed_price / reference_price`，截到 [0, 3]；
    面议/解析失败/0/999999 等无效价、参考价<=0 时返回 NaN。
    """
    raise NotImplementedError("TODO 1: 实现 price_gap_ratio")


def title_length(title: object) -> int:
    """TODO 2：标题长度特征；缺失返回 0。"""
    raise NotImplementedError("TODO 2: 实现 title_length")


def mae_by_group(
    frame: pd.DataFrame,
    y_true: np.ndarray,
    pred: np.ndarray,
    group_col: str,
) -> pd.DataFrame:
    """TODO 3：按一列切片算 n 与 MAE；列名固定为 group_col/n/mae。

    `y_true` 是真实值（例如 `sold_price_num`），`pred` 是预测值；
    两者长度必须与 `frame` 一致。
    """
    raise NotImplementedError("TODO 3: 实现 mae_by_group")
