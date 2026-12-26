"""第 33 章公平性审计教学样本：合成复核决策表。

数据是代码内构造，不落盘；`generate_cases()` 返回 600 行可审计表，
`split_cases()` 按组做固定 60/20/20 切分。分组、标签与代理字段都是
教学构造，不对应平台真实用户属性或审核结论。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from split import Splits

SEED = 2033
SPLIT_SEED = 2034
N_CASES = 600
GROUPS = ("甲", "乙")
GROUP_SIZES = {"甲": 360, "乙": 240}
BASE_RATES = {"甲": 0.20, "乙": 0.35}
FEATURE_COLUMNS = ("desc_score", "price_gap", "title_len", "seller_tenure_days")
LABEL = "needs_review"
TABLE_COLUMNS = ("case_id", "seller_group", *FEATURE_COLUMNS, LABEL)


def _draw_group(rng: np.random.Generator, group: str, n: int) -> pd.DataFrame:
    """按组抽 4 个特征；两组的分布不同，代理字段与组有可测关联。"""
    if group == "甲":
        tenure = rng.integers(240, 901, n)
        desc = rng.normal(68.0, 9.0, n)
        gap = rng.normal(-4.0, 22.0, n)
        title = rng.normal(30.0, 6.0, n)
    else:
        tenure = rng.integers(0, 301, n)
        desc = rng.normal(54.0, 9.0, n)
        gap = rng.normal(12.0, 22.0, n)
        title = rng.normal(22.0, 6.0, n)

    frame = pd.DataFrame(
        {
            "desc_score": np.clip(desc, 0.0, 100.0).round(1),
            "price_gap": np.clip(gap, -100.0, 150.0).round(1),
            "title_len": np.clip(title, 5.0, 60.0).round().astype(int),
            "seller_tenure_days": tenure.astype(int),
        }
    )
    return frame


def _label_group(
    rng: np.random.Generator,
    frame: pd.DataFrame,
    group: str,
) -> pd.Series:
    """按教学风险分排序取 top n；基率由组内名额固定，不是平台规则。"""
    risk = (
        0.045 * (60.0 - frame["desc_score"])
        + 0.018 * frame["price_gap"]
        + 0.035 * (28.0 - frame["title_len"])
        + 0.0015 * (300.0 - frame["seller_tenure_days"])
        + rng.normal(0.0, 0.6, len(frame))
    )
    n_pos = int(round(len(frame) * BASE_RATES[group]))
    order = np.argsort(risk.to_numpy())
    label = np.zeros(len(frame), dtype=int)
    label[order[-n_pos:]] = 1
    return pd.Series(label, index=frame.index, name=LABEL)


def generate_cases(seed: int = SEED) -> pd.DataFrame:
    """生成 600 行；行序与组内顺序由 seed 固定。"""
    rng = np.random.default_rng(seed)
    frames: list[pd.DataFrame] = []
    for group in GROUPS:
        frame = _draw_group(rng, group, GROUP_SIZES[group])
        frame[LABEL] = _label_group(rng, frame, group)
        frame["seller_group"] = group
        frames.append(frame)

    df = pd.concat(frames, ignore_index=True)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    df.insert(0, "case_id", [f"R{i:04d}" for i in range(1, len(df) + 1)])
    df = df[list(TABLE_COLUMNS)]
    from checks import validate_cases

    validate_cases(df)
    return df


def load_data(
    seed: int = SEED,
    split_seed: int = SPLIT_SEED,
) -> tuple[pd.DataFrame, Splits]:
    """一次取全表与切分；正文与命令行共用这一份口径。"""
    from split import split_cases

    df = generate_cases(seed)
    return df, split_cases(df, split_seed)
