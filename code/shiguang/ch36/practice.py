"""第 36 章练习：3 个必做 TODO；填完一个，去掉对应测试的 skip。"""

from __future__ import annotations

import numpy as np


def apply_review_threshold(scores, threshold: float) -> np.ndarray:
    """TODO 1：按冻结阈值判定是否送复核。

    返回与 `scores` 等长的布尔数组；`score >= threshold` 为 True。
    阈值来自 val 容量，test 只沿用，不重算。
    """
    raise NotImplementedError("TODO 1: 实现 apply_review_threshold")


def metric_row(name: str, model: float, baseline: float) -> dict[str, float | str]:
    """TODO 2：报告里的一行指标。

    返回 `name/model/baseline/diff/relative`；`diff = model - baseline`，
    `relative = diff / baseline`（baseline 为 0 时返回 NaN）。
    """
    raise NotImplementedError("TODO 2: 实现 metric_row")


def group_importance(feature_names, importances) -> dict[str, float]:
    """TODO 3：把逐列重要性加回业务组。

    分组优先级：先判 `*_missing` → 缺失（例如 `model_missing` 归“缺失”，
    不归“型号”）；再判 `model_`→型号，`category_`→品类，`condition`→成色，
    `usage`→使用月数，`has_box`→配件，其余→其他。
    负值按 0 计；返回组名到重要性之和的字典。
    """
    raise NotImplementedError("TODO 3: 实现 group_importance")
