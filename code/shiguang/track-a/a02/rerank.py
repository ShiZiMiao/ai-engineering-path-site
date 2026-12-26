"""A2 重排：可解释的规则/特征重排器（回链基础册第 54 章“成对特征重排器”）。

它不是 cross-encoder，也不是学习模型：只用四项互不相同的可解释特征——查询词
unigram 覆盖（覆盖率）、查询词 bigram 覆盖（词序/短语覆盖率）、池内 BM25、块长度
惩罚——加权求和，把候选池重排到 top_k。真实 cross-encoder 只放 L3 选做（需下载模型，
标“未验证”）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from embed import tokenize
from retrieve import BM25_B, BM25_K1, Hit


class _SimpleBM25:
    """给候选池里的每个块打一个可解释的稀疏分（池内 df 归一）。"""

    def __init__(self, texts: list[str]) -> None:
        self._tokens = [tokenize(text) for text in texts]
        total = max(1, len(self._tokens))
        self._avgdl = sum(len(tokens) for tokens in self._tokens) / total or 1.0
        self._df: dict[str, int] = {}
        for tokens in self._tokens:
            for term in set(tokens):
                self._df[term] = self._df.get(term, 0) + 1

    def score(self, query_tokens: list[str], index: int) -> float:
        tokens = self._tokens[index]
        if not tokens:
            return 0.0
        tf: dict[str, int] = {}
        for term in tokens:
            tf[term] = tf.get(term, 0) + 1
        dl = len(tokens)
        total = len(self._tokens)
        value = 0.0
        for term in query_tokens:
            freq = tf.get(term, 0)
            if not freq:
                continue
            df = self._df.get(term, 0)
            idf = math.log(1.0 + (total - df + 0.5) / (df + 0.5))
            value += (
                idf
                * freq
                * (BM25_K1 + 1.0)
                / (freq + BM25_K1 * (1.0 - BM25_B + BM25_B * dl / self._avgdl))
            )
        return value


@dataclass(frozen=True)
class RerankConfig:
    lexical: float = 0.5
    bm25: float = 0.3
    coverage: float = 0.2
    length_penalty: float = 0.05
    max_len_penalty_chars: int = 200


def _normalize(values: list[float]) -> list[float]:
    low, high = min(values), max(values)
    if high - low < 1e-12:
        return [0.0 for _ in values]
    return [(value - low) / (high - low) for value in values]


def _bigrams(tokens: list[str]) -> set[str]:
    """相邻 token 拼成的二元组集合（看词序/短语，与 unigram 集合不同）。"""
    return {"".join(tokens[index : index + 2]) for index in range(max(0, len(tokens) - 1))}


def rerank(pool: list[Hit], query: str, config: RerankConfig | None = None) -> list[Hit]:
    """按四项互不相同的可解释特征对候选池重排；同分保持原池顺序（确定性）。

    - lexical：查询词 unigram 在块里的覆盖率；
    - coverage：查询词 bigram 在块里的覆盖率（看词序/短语）；
    - bm25：池内 BM25；
    - length_penalty：块长惩罚。
    """
    if not pool:
        return []
    config = config or RerankConfig()
    query_tokens = tokenize(query)
    query_set = set(query_tokens)
    query_bigrams = _bigrams(query_tokens)
    texts = [hit.text for hit in pool]
    bm25 = _SimpleBM25(texts)

    lexical: list[float] = []
    coverage: list[float] = []
    bm25_raw: list[float] = []
    penalty: list[float] = []
    for index, hit in enumerate(pool):
        tokens = tokenize(hit.text)
        token_set = set(tokens)
        overlap = len(query_set & token_set)
        lexical.append(overlap / len(query_set) if query_set else 0.0)
        hit_bigrams = _bigrams(tokens)
        coverage.append(
            len(query_bigrams & hit_bigrams) / len(query_bigrams) if query_bigrams else 0.0
        )
        bm25_raw.append(bm25.score(query_tokens, index))
        penalty.append(min(1.0, len(hit.text) / max(1, config.max_len_penalty_chars)))

    lexical_n = _normalize(lexical)
    bm25_n = _normalize(bm25_raw)
    coverage_n = _normalize(coverage)

    scored: list[tuple[float, int, Hit]] = []
    for index, hit in enumerate(pool):
        value = (
            config.lexical * lexical_n[index]
            + config.bm25 * bm25_n[index]
            + config.coverage * coverage_n[index]
            - config.length_penalty * penalty[index]
        )
        scored.append((round(value, 6), index, hit))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        Hit(chunk_id=hit.chunk_id, doc_id=hit.doc_id, score=score, text=hit.text)
        for score, _, hit in scored
    ]
