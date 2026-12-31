"""b03 阶段专属指标与公共评测包的只读适配。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
通用 Recall@K / NDCG@K / MRR / ROC-AUC 以 code/shiguang/common/evaluation/ 为唯一真源，
本文件不重写这些公式，只补推荐链路的阶段指标（CTR LogLoss、候选命中率/阶段命中率、候选压缩比、覆盖率、多样性）。
公共包的 metrics.py 与本文件同名，按文件路径以别名 common_eval_metrics 只读加载，避免模块名冲突。
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Sequence

COMMON_EVALUATION = Path(__file__).resolve().parents[2] / "common" / "evaluation"
COMMON_METRICS_PATH = COMMON_EVALUATION / "metrics.py"


def _load_common_metrics() -> ModuleType:
    """按文件路径只读加载公共评测包 metrics.py，起别名避免与本文件冲突。"""
    if "common_eval_metrics" in sys.modules:
        return sys.modules["common_eval_metrics"]
    spec = importlib.util.spec_from_file_location("common_eval_metrics", COMMON_METRICS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载公共评测包：{COMMON_METRICS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["common_eval_metrics"] = module
    spec.loader.exec_module(module)
    return module


_common = _load_common_metrics()
MetricError = _common.MetricError
roc_auc_score = _common.roc_auc_score
ranking_metrics = _common.ranking_metrics

__all__ = [
    "COMMON_EVALUATION",
    "MetricError",
    "candidate_hit_rate",
    "compression_ratio",
    "coverage",
    "ctr_log_loss",
    "diversity",
    "evaluate_ranking",
    "roc_auc_score",
]


def ctr_log_loss(y_true: Sequence[int], probs: Sequence[float]) -> float:
    """CTR 预估的 LogLoss（二分类交叉熵）；概率先裁到 [1e-12, 1-1e-12] 防 log(0)。"""
    if len(y_true) != len(probs) or not y_true:
        raise MetricError("y_true 与 probs 必须等长且非空")
    eps = 1e-12
    total = 0.0
    for label, prob in zip(y_true, probs):
        clipped = min(max(float(prob), eps), 1.0 - eps)
        total += -(int(label) * math.log(clipped) + (1 - int(label)) * math.log(1.0 - clipped))
    return total / len(y_true)


def evaluate_ranking(rows: Sequence[dict[str, str]], k: int = 5) -> dict[str, Any]:
    """只读调用公共评测包的排序指标；rows 需含 user_id / rank / relevance 三列。"""
    contract = {
        "query_col": "user_id",
        "rank_col": "rank",
        "label_col": "relevance",
        "thresholds": {"k": k},
    }
    return ranking_metrics(rows, contract)


def candidate_hit_rate(
    relevant_by_user: dict[str, set[str]],
    candidates_by_user: dict[str, list[str]],
) -> float | None:
    """阶段命中率：在 val 有点击的用户里，候选集至少含 1 个点击项的用户比例。"""
    users = [user for user, relevant in relevant_by_user.items() if relevant]
    if not users:
        return None
    hit = 0
    for user in users:
        if set(candidates_by_user.get(user, [])) & relevant_by_user[user]:
            hit += 1
    return hit / len(users)


def compression_ratio(recall_total: int, coarse_total: int) -> float | None:
    """候选压缩比：召回候选总数 ÷ 粗排输出候选总数（越大说明粗排筛掉得越多）。"""
    if coarse_total <= 0:
        return None
    return recall_total / coarse_total


def coverage(final_lists: dict[str, list[str]], n_items: int) -> float | None:
    """覆盖率：最终列表里出现过的不同商品数 / 商品总数。"""
    if n_items <= 0:
        return None
    seen: set[str] = set()
    for item_ids in final_lists.values():
        seen.update(item_ids)
    return len(seen) / n_items


def diversity(
    final_lists: dict[str, list[str]],
    category_by_item: dict[str, int],
) -> float | None:
    """多样性：每个用户最终列表里不同品类数 / 列表长度，再按用户平均。"""
    ratios: list[float] = []
    for item_ids in final_lists.values():
        if not item_ids:
            continue
        categories = {category_by_item[item_id] for item_id in item_ids if item_id in category_by_item}
        ratios.append(len(categories) / len(item_ids))
    if not ratios:
        return None
    return sum(ratios) / len(ratios)
