"""按组做固定 60/20/20 切分；切分 seed 与数据 seed 分开记录。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from data import GROUPS


@dataclass(frozen=True)
class Splits:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame


def split_cases(df: pd.DataFrame, seed: int) -> Splits:
    """甲 216/72/72，乙 144/48/48；同一 case_id 只进一个 split。"""
    rng = np.random.default_rng(seed)
    parts: dict[str, list[pd.DataFrame]] = {"train": [], "val": [], "test": []}
    for group in GROUPS:
        idx = df.index[df["seller_group"] == group].to_numpy()
        idx = rng.permutation(idx)
        n = len(idx)
        n_train = int(round(0.6 * n))
        n_val = int(round(0.2 * n))
        parts["train"].append(df.loc[idx[:n_train]])
        parts["val"].append(df.loc[idx[n_train : n_train + n_val]])
        parts["test"].append(df.loc[idx[n_train + n_val :]])

    def _clean(chunks: list[pd.DataFrame]) -> pd.DataFrame:
        return pd.concat(chunks).sort_index().reset_index(drop=True)

    return Splits(
        train=_clean(parts["train"]),
        val=_clean(parts["val"]),
        test=_clean(parts["test"]),
    )
