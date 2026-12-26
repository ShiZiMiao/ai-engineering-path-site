"""b06 排序指标适配：只读复用公共评测包，不重写 NDCG/MRR 公式。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
`code/shiguang/common/evaluation/metrics.py` 是排序指标唯一真源：本文件按文件路径
以别名 common_eval_metrics 只读加载 ranking_metrics（NDCG@K、MRR、Recall@K），
只把 b06 的排序结果整理成公共包要求的行/契约格式；公共包未提供的诊断统计
（如每查询平均、空列表保护）在本文件按薄封装补充，不复制公式。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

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
ranking_metrics = _common.ranking_metrics

__all__ = ["COMMON_EVALUATION", "MetricError", "ranking_metrics", "ranking_summary"]


def ranking_summary(
    ranked_by_query: Mapping[str, Sequence[str]],
    relevance: Mapping[tuple[str, str], int],
    k: int = 10,
) -> dict[str, Any]:
    """把排序结果整理成公共包行格式，只读调用 ranking_metrics 取平均 NDCG@K / MRR / Recall@K。

    相关性标签只用于评估，不进入特征；按 query 分组、rank 从 1 开始。
    空排序列表的查询跳过（公共包要求每个查询至少一行）。
    """
    if k <= 0:
        raise MetricError("k 必须是正整数")
    rows: list[dict[str, str]] = []
    for query_id in sorted(ranked_by_query):
        docs = list(ranked_by_query[query_id])
        if not docs:
            continue
        for rank, doc_id in enumerate(docs, start=1):
            rel = int(relevance.get((query_id, doc_id), 0))
            rows.append({"query_id": query_id, "doc_id": doc_id, "rank": str(rank), "relevance": str(rel)})
    if not rows:
        raise MetricError("没有任何可评估的查询-文档排序")
    contract = {"query_col": "query_id", "rank_col": "rank", "label_col": "relevance", "thresholds": {"k": k}}
    result = ranking_metrics(rows, contract)
    return {
        "k": int(result["k"]),
        "queries": int(result["queries"]),
        "ndcg_at_k": result["metrics"].get("ndcg_at_k"),
        "mrr": result["metrics"].get("mrr"),
        "recall_at_k": result["metrics"].get("recall_at_k"),
        "unavailable": result.get("unavailable", {}),
    }
