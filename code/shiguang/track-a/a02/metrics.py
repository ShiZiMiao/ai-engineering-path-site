"""A2 RAG 评测指标：检索四指标（标准口径）+ A1 并列基线 + 回答/引用规则占位。

口径（文档级，gold = `gold_doc_ids`）：
- 标准 Recall@K = |gold ∩ topK| / |gold|；Precision@K = |gold ∩ topK| / K；
  MRR = 首个 gold 文档排名倒数（无命中记 0）；NDCG@K = 二值 DCG/IDCG（gold=1）。
- A1 专用口径：`recall_at_k` 是“top-K 文档集合里是否至少命中一个 gold（任一命中记 1）”。
  同名不同义，A2 保留它做并列基线并明确标注，不改 A1 的读数。

回答/引用指标（Faithfulness、Answer Relevance、Context Precision/Recall）在无 LLM 时
只按“规则/字面占位”计算，样例是构造示例，不是 LLM-as-judge，不进 test 结果表，
也不合成单一总分；文档级近似，非 claim 级（claim 级留 A12/L3）。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from data import RQQuery
from embed import tokenize
from retrieve import Hit


@dataclass(frozen=True)
class RetrievalMetrics:
    recall_at_k: float
    precision_at_k: float
    mrr: float
    ndcg_at_k: float
    a1_recall_at_k: float


def _hit_docs(hits: list[Hit], k: int) -> list[str]:
    seen: list[str] = []
    for hit in hits[:k]:
        if hit.doc_id not in seen:
            seen.append(hit.doc_id)
    return seen


def recall_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """标准文档级 Recall@K：命中的 gold 文档数 / gold 文档总数。"""
    gold = set(gold_doc_ids)
    if not gold:
        return 0.0
    return len(gold & set(_hit_docs(hits, k))) / len(gold)


def precision_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """文档级 Precision@K：命中的 gold 文档数 / K。"""
    if k <= 0:
        return 0.0
    gold = set(gold_doc_ids)
    return len(gold & set(_hit_docs(hits, k))) / k


def reciprocal_rank(hits: list[Hit], gold_doc_ids: list[str]) -> float:
    """首个 gold 文档排名倒数；无命中为 0。"""
    gold = set(gold_doc_ids)
    for rank, hit in enumerate(hits, start=1):
        if hit.doc_id in gold:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """二值相关性 NDCG@K：gold 文档记 1，其余记 0；IDCG 按 min(|gold|, K) 个 1 算。

    同一文档的多个块只按第一次出现的名次计一次（文档级口径）。
    """
    gold = set(gold_doc_ids)
    if not gold or k <= 0:
        return 0.0
    ranked_docs = _hit_docs(hits, k)
    dcg = 0.0
    for rank, doc_id in enumerate(ranked_docs, start=1):
        if doc_id in gold:
            dcg += 1.0 / math.log2(rank + 1)
    ideal_hits = min(len(gold), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg if idcg else 0.0


def a1_recall_at_k(hits: list[Hit], gold_doc_ids: list[str], k: int) -> float:
    """A1 专用口径：top-K 里是否至少命中一个 gold（任一命中记 1），不是标准 IR recall。"""
    gold = set(gold_doc_ids)
    return 1.0 if gold & set(hit.doc_id for hit in hits[:k]) else 0.0


def evaluate_retrieval(
    hits: list[Hit],
    query: RQQuery,
    k: int,
) -> RetrievalMetrics:
    gold = query["gold_doc_ids"]
    return RetrievalMetrics(
        recall_at_k=round(recall_at_k(hits, gold, k), 4),
        precision_at_k=round(precision_at_k(hits, gold, k), 4),
        mrr=round(reciprocal_rank(hits, gold), 4),
        ndcg_at_k=round(ndcg_at_k(hits, gold, k), 4),
        a1_recall_at_k=round(a1_recall_at_k(hits, gold, k), 4),
    )


def summarize(rows: list[RetrievalMetrics]) -> dict[str, float]:
    if not rows:
        return {
            "recall_at_k": 0.0,
            "precision_at_k": 0.0,
            "mrr": 0.0,
            "ndcg_at_k": 0.0,
            "a1_recall_at_k": 0.0,
        }
    count = len(rows)
    return {
        "recall_at_k": round(sum(row.recall_at_k for row in rows) / count, 4),
        "precision_at_k": round(sum(row.precision_at_k for row in rows) / count, 4),
        "mrr": round(sum(row.mrr for row in rows) / count, 4),
        "ndcg_at_k": round(sum(row.ndcg_at_k for row in rows) / count, 4),
        "a1_recall_at_k": round(sum(row.a1_recall_at_k for row in rows) / count, 4),
    }


# ---- 回答/引用指标：文档级 gold + 规则占位（定义 + 占位 + 边界） ----


def _token_set(text: str) -> set[str]:
    return set(tokenize(text))


def faithfulness_stub(answer_text: str, context_text: str) -> float:
    """Faithfulness（规则占位）：答案去掉引用后，句子里能字面出现在上下文的比例。

    边界：字面支持不等于语义蕴含，不是 LLM-as-judge；仅作构造示例。
    """
    core = _strip_citations(answer_text)
    sentences = [
        piece.strip() for piece in core.replace("。", "。\n").splitlines() if piece.strip()
    ]
    if not sentences:
        return 0.0
    supported = 0
    for sentence in sentences:
        grams = _token_set(sentence)
        if not grams:
            continue
        context_grams = _token_set(context_text)
        if len(grams & context_grams) / len(grams) >= 0.5:
            supported += 1
    return supported / len(sentences)


def answer_relevance_stub(answer_text: str, query: str) -> float:
    """Answer Relevance（规则占位）：答案与查询的字面词覆盖比例。

    边界：字面覆盖不等于语义相关；不是 LLM-as-judge；仅作构造示例。
    """
    query_tokens = _token_set(query)
    answer_tokens = _token_set(_strip_citations(answer_text))
    if not query_tokens:
        return 0.0
    return len(query_tokens & answer_tokens) / len(query_tokens)


def _strip_citations(text: str) -> str:
    return re.sub(r"\[KB\d{4}#c\d{2}\]", "", text)


def context_precision(hits: list[Hit], gold_doc_ids: list[str]) -> float:
    """Context Precision（文档级近似）：上下文中来自 gold 文档的片段数 / 片段总数。"""
    if not hits:
        return 0.0
    gold = set(gold_doc_ids)
    return sum(hit.doc_id in gold for hit in hits) / len(hits)


def context_recall(hits: list[Hit], gold_doc_ids: list[str]) -> float:
    """Context Recall（文档级近似）：上下文覆盖的 gold 文档数 / gold 文档总数。"""
    gold = set(gold_doc_ids)
    if not gold:
        return 0.0
    return len(gold & {hit.doc_id for hit in hits}) / len(gold)


def slice_by_doc_type(
    queries: list[RQQuery],
    doc_types: dict[str, str],
) -> dict[str, list[RQQuery]]:
    """按 gold 文档的 doc_type 分组（只读派生，不新增标注）。"""
    slices: dict[str, list[RQQuery]] = {}
    for query in queries:
        types = tuple(
            sorted({doc_types[doc_id] for doc_id in query["gold_doc_ids"] if doc_id in doc_types})
        )
        key = "+".join(types) if types else "unknown"
        slices.setdefault(key, []).append(query)
    return slices
