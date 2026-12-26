"""b05 阶段专属指标与公共评测包的只读适配。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
通用 ROC-AUC / 排序指标 / 回归指标以 code/shiguang/common/evaluation/ 为唯一真源，
本文件不重写这些公式，只补本目录需要的 LogLoss（公共包未提供，本目录补充）
以及召回/多目标的诊断统计（Recall@K、候选覆盖、热门占比、冲突相关等）。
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
classification_metrics = _common.classification_metrics
regression_metrics = _common.regression_metrics

__all__ = [
    "COMMON_EVALUATION",
    "MetricError",
    "classification_metrics",
    "ctr_log_loss",
    "dwell_regression_metrics",
    "ndcg_at_k",
    "popular_share",
    "rank_correlation",
    "recall_at_k",
    "regression_metrics",
    "roc_auc_score",
    "topk_overlap",
]


def ctr_log_loss(y_true: Sequence[int], probs: Sequence[float]) -> float:
    """二分类交叉熵（公共包未提供，本目录补充）；概率先裁到 [1e-12, 1-1e-12] 防 log(0)。"""
    if len(y_true) != len(probs) or not y_true:
        raise MetricError("y_true 与 probs 必须等长且非空")
    eps = 1e-12
    total = 0.0
    for label, prob in zip(y_true, probs):
        clipped = min(max(float(prob), eps), 1.0 - eps)
        total += -(int(label) * math.log(clipped) + (1 - int(label)) * math.log(1.0 - clipped))
    return total / len(y_true)


def dwell_regression_metrics(actual: Sequence[float], predicted: Sequence[float]) -> dict[str, Any]:
    """停留时长回归指标：转成公共评审包要求的行/契约，只读调用 regression_metrics。"""
    if len(actual) != len(predicted) or not actual:
        raise MetricError("actual 与 predicted 必须等长且非空")
    rows = [{"actual": str(float(y)), "predicted": str(float(y_hat))} for y, y_hat in zip(actual, predicted)]
    contract = {"label_col": "actual", "score_col": "predicted"}
    result = regression_metrics(rows, contract)
    return {"n": result["n"], "metrics": result["metrics"], "unavailable": result["unavailable"]}


def recall_at_k(
    truth_by_user: dict[str, set[str]],
    ranked_by_user: dict[str, list[str]],
    k: int,
) -> float | None:
    """Recall@K：按用户平均，前 K 个候选命中的正例数 / 该用户全部正例数（无正例用户不计）。"""
    if k <= 0:
        raise MetricError("k 必须是正整数")
    values: list[float] = []
    for user_id, truth in sorted(truth_by_user.items()):
        if not truth:
            continue
        ranked = ranked_by_user.get(user_id, [])[:k]
        hits = sum(1 for item_id in ranked if item_id in truth)
        values.append(hits / len(truth))
    if not values:
        return None
    return sum(values) / len(values)


def popular_share(ranked_by_user: dict[str, list[str]], hot_items: set[str]) -> float:
    """候选/曝光列表里，热门商品占所有位置的比例（热门集合由调用方给定）。"""
    total = 0
    hits = 0
    for item_ids in ranked_by_user.values():
        total += len(item_ids)
        hits += sum(1 for item_id in item_ids if item_id in hot_items)
    return hits / total if total else 0.0


def ndcg_at_k(
    ranked_by_user: dict[str, list[str]],
    relevance: dict[tuple[str, str], int],
    k: int,
) -> float | None:
    """按用户平均的 nDCG@K：relevance 为 (user_id, item_id) -> 非负相关性分档。"""
    if k <= 0:
        raise MetricError("k 必须是正整数")
    values: list[float] = []
    for user_id, ranked in sorted(ranked_by_user.items()):
        user_gains = {item_id: gain for (uid, item_id), gain in relevance.items() if uid == user_id and gain > 0}
        if not user_gains:
            continue
        gains = [user_gains.get(item_id, 0) for item_id in ranked[:k]]
        dcg = sum((2**gain - 1) / math.log2(idx + 2) for idx, gain in enumerate(gains))
        ideal = sorted(user_gains.values(), reverse=True)[:k]
        idcg = sum((2**gain - 1) / math.log2(idx + 2) for idx, gain in enumerate(ideal))
        if idcg > 0:
            values.append(dcg / idcg)
    if not values:
        return None
    return sum(values) / len(values)


def _average_ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda idx: values[idx])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def rank_correlation(first: Sequence[float], second: Sequence[float]) -> float | None:
    """Spearman 秩相关（并列取平均秩）；任一序列无方差时返回 None。"""
    if len(first) != len(second) or not first:
        raise MetricError("first 与 second 必须等长且非空")
    ranks_a = _average_ranks(first)
    ranks_b = _average_ranks(second)
    mean_a = sum(ranks_a) / len(ranks_a)
    mean_b = sum(ranks_b) / len(ranks_b)
    cov = sum((a - mean_a) * (b - mean_b) for a, b in zip(ranks_a, ranks_b))
    var_a = sum((a - mean_a) ** 2 for a in ranks_a)
    var_b = sum((b - mean_b) ** 2 for b in ranks_b)
    if var_a <= 0.0 or var_b <= 0.0:
        return None
    return cov / math.sqrt(var_a * var_b)


def topk_overlap(
    first_ranking: Sequence[str],
    second_ranking: Sequence[str],
    k: int,
) -> float | None:
    """两个 top-K 列表的重合比例（交集大小 ÷ K，列表不足 K 时按较短长度算）。"""
    if k <= 0:
        raise MetricError("k 必须是正整数")
    head_a = set(first_ranking[:k])
    head_b = set(second_ranking[:k])
    denom = min(k, len(head_a | head_b))
    if denom == 0:
        return None
    return len(head_a & head_b) / denom
