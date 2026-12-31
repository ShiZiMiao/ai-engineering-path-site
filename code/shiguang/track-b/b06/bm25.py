"""b06 BM25 打分与召回（教学最小实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
BM25 公式与 k1/b 的作用回链基础册第 54 章；本文件只从零实现小规模打分与召回，
不重推公式推导，不建 ANN 索引，不替代生产检索引擎。
"""

from __future__ import annotations

import math
from typing import Any, Sequence

from inverted_index import InvertedIndex, build_inverted_index
from query import tokenize


class BM25Index:
    """基于倒排索引的 BM25：词频饱和、逆文档频率、文档长度归一化。"""

    def __init__(self, docs: Sequence[dict[str, Any]], k1: float = 1.5, b: float = 0.75) -> None:
        self.index: InvertedIndex = build_inverted_index(docs)
        self.k1 = float(k1)
        self.b = float(b)
        self.doc_ids = list(self.index.doc_ids)
        self.postings = self.index.postings
        self.doc_len = list(self.index.doc_len)
        self.avgdl = float(self.index.avgdl)
        self.n_docs = int(self.index.n_docs)

    def idf(self, token: str) -> float:
        """逆文档频率：含该词的文档越多，权重越低。"""
        df = len(self.postings.get(token, {}))
        return math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)

    def score_one(self, query_tokens: Sequence[str], doc_idx: int) -> float:
        """给一篇文档按查询词项打 BM25 分；无词项命中为 0。"""
        score = 0.0
        length = self.doc_len[doc_idx]
        for token in query_tokens:
            tf = self.postings.get(token, {}).get(doc_idx, 0)
            if tf == 0:
                continue
            denominator = tf + self.k1 * (1.0 - self.b + self.b * length / self.avgdl)
            score += self.idf(token) * tf * (self.k1 + 1.0) / denominator
        return score

    def scores(self, query_tokens: Sequence[str]) -> list[float]:
        """对全部文档打分，返回按文档下标排列的分数列表。"""
        return [self.score_one(query_tokens, doc_idx) for doc_idx in range(self.n_docs)]

    def search_tokens(self, query_tokens: Sequence[str], k: int = 20) -> list[tuple[int, float]]:
        """按查询 token 取 top-K 候选：只返回分数大于 0 的文档，按分数降序、下标升序打破并列。"""
        if k <= 0:
            raise ValueError("k 必须是正整数")
        scored = [(doc_idx, self.score_one(query_tokens, doc_idx)) for doc_idx in range(self.n_docs)]
        positive = [(doc_idx, score) for doc_idx, score in scored if score > 0.0]
        positive.sort(key=lambda item: (-item[1], item[0]))
        return positive[:k]

    def search_text(self, text: str, k: int = 20) -> list[tuple[int, float]]:
        """直接用原始查询文本（不经过同义词扩展）检索；需要扩展时请传 expanded_tokens。"""
        return self.search_tokens(tokenize(text), k=k)
