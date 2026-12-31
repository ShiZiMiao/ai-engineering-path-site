"""b05 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations

from typing import Sequence


def sample_negatives(
    positives: Sequence[tuple[str, str]],
    all_items: Sequence[str],
    seed: int,
    ratio: int = 2,
) -> list[tuple[str, str]]:
    """TODO 1：随机负采样：按正样本顺序，每个正样本 (user, pos_item) 抽 ratio 个负商品（不能等于 pos_item），返回 [(user, neg_item)]。"""
    raise NotImplementedError("TODO 1: sample_negatives")


def is_false_negative(
    user_id: str,
    item_id: str,
    clicked_by_user: dict[str, set[str]],
    category_by_user: dict[str, set[int]],
    item_category: dict[str, int],
) -> bool:
    """TODO 2：若用户点过该商品或点过同品类商品（且该商品属于同品类），返回 True。"""
    raise NotImplementedError("TODO 2: is_false_negative")


def mean_pool(vectors: Sequence[Sequence[float]], mask: Sequence[int]) -> list[float]:
    """TODO 3：对行为向量按 mask 取平均（mask 全 0 返回全 0）；只依赖清单与 zip。"""
    raise NotImplementedError("TODO 3: mean_pool")


def check_time_window(train_times: Sequence[int], val_times: Sequence[int], leak_count: int) -> bool:
    """TODO 4：train 最大值 < val 最小值 且 leak_count == 0 时返回 True。"""
    raise NotImplementedError("TODO 4: check_time_window")


def mask_convert_loss(labels: Sequence[int], probs: Sequence[float], mask: Sequence[int]) -> float:
    """TODO 5：只对 mask==1 的位置算二分类交叉熵（概率裁到 [1e-12, 1-1e-12]），mask 全 0 返回 0.0。"""
    raise NotImplementedError("TODO 5: mask_convert_loss")
