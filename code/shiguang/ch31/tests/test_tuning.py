"""调参测试：TimeSeriesSplit 有序且不重叠。"""

from __future__ import annotations

import numpy as np
from tuning import time_cv


def test_time_cv_is_ordered_and_disjoint() -> None:
    x = np.arange(40).reshape(-1, 1)
    splits = list(time_cv(4).split(x))
    assert len(splits) == 4
    for train_idx, val_idx in splits:
        assert train_idx.max() < val_idx.min()
