"""评测最小实现：分类、回归、排序与偏好指标；共享契约与夹具读取工具。

只使用 Python 3.12 标准库。fixtures/ 下全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
约定：契约只做角色映射与阈值/容差/seed 配置；缺角色、缺阈值或缺 seed 时抛出 MetricError，不静默给默认值。
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any, Sequence


class MetricError(ValueError):
    """契约、输入或计算前提不满足时抛出；CLI 捕获后以退出码 2 结束。"""


def read_csv_rows(path: str | Path) -> tuple[list[dict[str, str]], list[str]]:
    """读取测试夹具 CSV：跳过空行与 `#` 注释行；文件不存在或无表头时报错。"""
    p = Path(path)
    if not p.exists():
        raise MetricError(f"输入文件不存在：{p}")
    with p.open(encoding="utf-8", newline="") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise MetricError(f"输入文件为空（或只有注释）：{p}")
    reader = csv.DictReader(lines)
    if not reader.fieldnames:
        raise MetricError(f"输入文件缺少表头：{p}")
    return list(reader), list(reader.fieldnames)


def load_contract(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise MetricError(f"契约文件不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetricError(f"契约不是合法 JSON：{p}（{exc}）") from exc
    if not isinstance(data, dict):
        raise MetricError(f"契约顶层必须是 JSON 对象：{p}")
    return data


def require_role(contract: dict[str, Any], key: str) -> str:
    value = contract.get(key)
    if not isinstance(value, str) or not value.strip():
        raise MetricError(f"契约缺少角色 {key}（不能为 null 或空）")
    return value


def require_threshold(contract: dict[str, Any], key: str) -> float:
    thresholds = contract.get("thresholds")
    if not isinstance(thresholds, dict) or key not in thresholds:
        raise MetricError(f"契约缺少 thresholds.{key}（不提供默认值）")
    value = thresholds[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MetricError(f"thresholds.{key} 必须是数值")
    return float(value)


def require_column(rows: Sequence[dict[str, str]], col: str) -> None:
    if rows and col not in rows[0]:
        raise MetricError(f"输入缺少列 {col}（检查契约角色映射）")


def _parse_float(value: str, field_name: str, row_index: int) -> float:
    text = (value or "").strip()
    if not text:
        raise MetricError(f"第 {row_index + 1} 行 {field_name} 为空，无法解析为数值")
    try:
        number = float(text)
    except ValueError as exc:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是数值") from exc
    if math.isnan(number) or math.isinf(number):
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是有限数值")
    return number


def _parse_binary_label(value: str, field_name: str, row_index: int) -> int:
    text = (value or "").strip()
    if text not in {"0", "1"}:
        raise MetricError(f"第 {row_index + 1} 行 {field_name}={value!r} 不是 0/1 标签")
    return int(text)


def _safe_div(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def roc_auc_score(labels: Sequence[int], scores: Sequence[float]) -> float | None:
    """秩和法 ROC-AUC；只有单一类别时返回 None（调用方给原因）。"""
    positives = sum(1 for y in labels if y == 1)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        average_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = average_rank
        i = j + 1
    rank_sum_pos = sum(ranks[i] for i, y in enumerate(labels) if y == 1)
    return (rank_sum_pos - positives * (positives + 1) / 2.0) / (positives * negatives)


def _classification_core(labels: Sequence[int], scores: Sequence[float], threshold: float) -> dict[str, Any]:
    predictions = [1 if s >= threshold else 0 for s in scores]
    tp = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 1)
    fp = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 1)
    tn = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 0)
    fn = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 0)
    n = len(labels)
    metrics: dict[str, float | None] = {}
    reasons: dict[str, str] = {}
    metrics["accuracy"] = _safe_div(tp + tn, n)
    if metrics["accuracy"] is None:
        reasons["accuracy"] = "样本数为 0"
    metrics["precision"] = _safe_div(tp, tp + fp)
    if metrics["precision"] is None:
        reasons["precision"] = "没有预测正例，precision 分母为 0"
    metrics["recall"] = _safe_div(tp, tp + fn)
    if metrics["recall"] is None:
        reasons["recall"] = "没有实际正例，recall 分母为 0"
    if metrics["precision"] is None or metrics["recall"] is None:
        metrics["f1"] = None
        reasons["f1"] = "precision 或 recall 无定义"
    elif metrics["precision"] + metrics["recall"] == 0:
        metrics["f1"] = None
        reasons["f1"] = "precision 与 recall 均为 0"
    else:
        metrics["f1"] = 2 * metrics["precision"] * metrics["recall"] / (metrics["precision"] + metrics["recall"])
    metrics["roc_auc"] = roc_auc_score(labels, scores)
    if metrics["roc_auc"] is None:
        reasons["roc_auc"] = "只有一个类别，ROC-AUC 无定义"
    return {
        "n": n,
        "threshold": threshold,
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "metrics": metrics,
        "unavailable": reasons,
    }


def classification_metrics(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    label_col = require_role(contract, "label_col")
    score_col = require_role(contract, "score_col")
    threshold = require_threshold(contract, "classification_threshold")
    require_column(rows, label_col)
    require_column(rows, score_col)
    if not rows:
        raise MetricError("输入为空，无法计算分类指标")
    labels = [_parse_binary_label(row.get(label_col, ""), label_col, i) for i, row in enumerate(rows)]
    scores = [_parse_float(row.get(score_col, ""), score_col, i) for i, row in enumerate(rows)]
    result = _classification_core(labels, scores, threshold)
    result["task"] = "classification"
    result["status"] = "ok"
    group_col = contract.get("group_col")
    if isinstance(group_col, str) and group_col.strip():
        require_column(rows, group_col)
        min_support_raw = (contract.get("thresholds") or {}).get("min_support")
        if isinstance(min_support_raw, bool) or not isinstance(min_support_raw, (int, float)):
            result["subgroups"] = {
                "status": "skip",
                "reason": "契约缺少 thresholds.min_support，不计算分层切片",
            }
        else:
            min_support = int(min_support_raw)
            buckets: dict[str, list[int]] = {}
            for idx, row in enumerate(rows):
                buckets.setdefault((row.get(group_col) or "").strip(), []).append(idx)
            subgroups: dict[str, Any] = {"min_support": min_support, "groups": {}}
            for name in sorted(buckets):
                idxs = buckets[name]
                if len(idxs) < min_support:
                    subgroups["groups"][name] = {
                        "status": "skip",
                        "n": len(idxs),
                        "reason": f"样本数 {len(idxs)} < min_support {min_support}",
                    }
                else:
                    sub = _classification_core(
                        [labels[i] for i in idxs],
                        [scores[i] for i in idxs],
                        threshold,
                    )
                    subgroups["groups"][name] = {"status": "ok", **sub}
            result["subgroups"] = subgroups
    return result


def regression_metrics(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """回归指标：label_col 是实际值，score_col 是模型预测值；MAPE 返回百分数。"""
    label_col = require_role(contract, "label_col")
    score_col = require_role(contract, "score_col")
    require_column(rows, label_col)
    require_column(rows, score_col)
    if not rows:
        raise MetricError("输入为空，无法计算回归指标")
    actual = [_parse_float(row.get(label_col, ""), label_col, i) for i, row in enumerate(rows)]
    predicted = [_parse_float(row.get(score_col, ""), score_col, i) for i, row in enumerate(rows)]
    n = len(actual)
    abs_errors = [abs(y - y_hat) for y, y_hat in zip(actual, predicted)]
    sq_errors = [(y - y_hat) ** 2 for y, y_hat in zip(actual, predicted)]
    metrics: dict[str, float | None] = {}
    reasons: dict[str, str] = {}
    metrics["mae"] = sum(abs_errors) / n
    metrics["rmse"] = math.sqrt(sum(sq_errors) / n)
    mean_actual = sum(actual) / n
    sst = sum((y - mean_actual) ** 2 for y in actual)
    metrics["r2"] = None if sst == 0 else 1.0 - sum(sq_errors) / sst
    if metrics["r2"] is None:
        reasons["r2"] = "实际值方差为 0，R² 无定义"
    if any(abs(y) < 1e-12 for y in actual):
        metrics["mape"] = None
        reasons["mape"] = "实际值含 0 或接近 0，MAPE 无定义；改用 MAE/RMSE"
    else:
        metrics["mape"] = sum(abs((y_hat - y) / y) for y, y_hat in zip(actual, predicted)) / n * 100.0
    return {
        "task": "regression",
        "status": "ok",
        "n": n,
        "metrics": metrics,
        "unavailable": reasons,
        "units": {"mae": "y 的单位", "rmse": "y 的单位", "r2": "无量纲", "mape": "百分比（0–100）"},
    }


def _dcg(gains: Sequence[float], k: int) -> float:
    total = 0.0
    for index, gain in enumerate(gains[:k], start=1):
        total += gain / math.log2(index + 1)
    return total


def ranking_metrics(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """排序指标：按 query_col 分组，rank_col 升序即排序位置，label_col 是相关性分档（非负整数）。

    Recall@K 与 NDCG@K 按 thresholds.k 截断；MRR 不按 K 截断，在完整返回列表里找首个相关位置。
    """
    query_col = require_role(contract, "query_col")
    rank_col = require_role(contract, "rank_col")
    label_col = require_role(contract, "label_col")
    k_raw = require_threshold(contract, "k")
    k = int(k_raw)
    if k <= 0:
        raise MetricError("thresholds.k 必须是正整数")
    require_column(rows, query_col)
    require_column(rows, rank_col)
    require_column(rows, label_col)
    if not rows:
        raise MetricError("输入为空，无法计算排序指标")
    grouped: dict[str, list[tuple[int, int, str, float]]] = {}
    for i, row in enumerate(rows):
        query = (row.get(query_col) or "").strip()
        if not query:
            raise MetricError(f"第 {i + 1} 行 {query_col} 为空")
        rank = _parse_float(row.get(rank_col, ""), rank_col, i)
        if rank != int(rank) or rank < 1:
            raise MetricError(f"第 {i + 1} 行 {rank_col}={row.get(rank_col)!r} 不是正整数")
        rel = _parse_float(row.get(label_col, ""), label_col, i)
        if rel != int(rel) or rel < 0:
            raise MetricError(f"第 {i + 1} 行 {label_col}={row.get(label_col)!r} 不是非负整数相关性")
        grouped.setdefault(query, []).append((int(rank), i, query, rel))
    per_query: dict[str, dict[str, Any]] = {}
    recall_values: list[float] = []
    mrr_values: list[float] = []
    ndcg_values: list[float] = []
    for query in sorted(grouped):
        items = sorted(grouped[query], key=lambda item: item[0])
        ranks = [item[0] for item in items]
        if len(set(ranks)) != len(ranks):
            raise MetricError(f"查询 {query} 的 {rank_col} 有重复值，排序位置必须唯一")
        relevance = [item[3] for item in items]
        total_relevant = sum(1 for rel in relevance if rel > 0)
        hits = sum(1 for rel in relevance[:k] if rel > 0)
        recall_at_k: float | None
        if total_relevant == 0:
            recall_at_k = None
        else:
            recall_at_k = hits / total_relevant
        mrr: float | None = None
        for position, rel in enumerate(relevance, start=1):
            if rel > 0:
                mrr = 1.0 / position
                break
        gains = [float(2 ** int(rel) - 1) for rel in relevance]
        ideal_gains = sorted(gains, reverse=True)
        idcg = _dcg(ideal_gains, k)
        ndcg_at_k: float | None = None if idcg == 0 else _dcg(gains, k) / idcg
        per_query[query] = {
            "n": len(items),
            "recall_at_k": recall_at_k,
            "mrr": mrr,
            "ndcg_at_k": ndcg_at_k,
        }
        if recall_at_k is not None:
            recall_values.append(recall_at_k)
        if mrr is not None:
            mrr_values.append(mrr)
        if ndcg_at_k is not None:
            ndcg_values.append(ndcg_at_k)
    metrics = {
        "recall_at_k": sum(recall_values) / len(recall_values) if recall_values else None,
        "mrr": sum(mrr_values) / len(mrr_values) if mrr_values else None,
        "ndcg_at_k": sum(ndcg_values) / len(ndcg_values) if ndcg_values else None,
    }
    reasons: dict[str, str] = {}
    for name, values in (("recall_at_k", recall_values), ("mrr", mrr_values), ("ndcg_at_k", ndcg_values)):
        if metrics[name] is None and not values:
            reasons[name] = "没有任何查询含相关样本，指标无定义"
    return {
        "task": "ranking",
        "status": "ok",
        "k": k,
        "queries": len(grouped),
        "metrics": metrics,
        "unavailable": reasons,
        "per_query": per_query,
    }


def preference_metrics(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """成对偏好：human_choice_col 取 v1/v2/tie，输出含 tie 口径的胜率与计数矩阵。"""
    choice_col = require_role(contract, "human_choice_col")
    preference_cols = contract.get("preference_cols")
    if not isinstance(preference_cols, list) or len(preference_cols) != 2:
        raise MetricError("契约缺少 preference_cols（需要两个候选文本列名）")
    require_column(rows, choice_col)
    if not rows:
        raise MetricError("输入为空，无法计算成对胜率")
    allowed = (contract.get("allowed_values") or {}).get(choice_col, ["v1", "v2", "tie"])
    counts = {"v1": 0, "v2": 0, "tie": 0}
    for i, row in enumerate(rows):
        choice = (row.get(choice_col) or "").strip()
        if choice not in allowed or choice not in counts:
            raise MetricError(f"第 {i + 1} 行 {choice_col}={row.get(choice_col)!r} 不在允许取值 {allowed}")
        counts[choice] += 1
    n = len(rows)
    non_tie = counts["v1"] + counts["v2"]
    metrics: dict[str, float | None] = {
        "v1_win_rate_all": counts["v1"] / n,
        "v2_win_rate_all": counts["v2"] / n,
        "tie_rate": counts["tie"] / n,
        "v1_win_rate_non_tie": counts["v1"] / non_tie if non_tie else None,
        "v2_win_rate_non_tie": counts["v2"] / non_tie if non_tie else None,
    }
    reasons: dict[str, str] = {}
    if non_tie == 0:
        reasons["v1_win_rate_non_tie"] = "全部为 tie，非并列胜率分母为 0"
        reasons["v2_win_rate_non_tie"] = "全部为 tie，非并列胜率分母为 0"
    return {
        "task": "preference",
        "status": "ok",
        "n": n,
        "choice_col": choice_col,
        "counts": counts,
        "metrics": metrics,
        "unavailable": reasons,
        "note": "胜率同时给含 tie 口径（分母为全部 n）与非 tie 口径（分母为 v1+v2）",
    }
