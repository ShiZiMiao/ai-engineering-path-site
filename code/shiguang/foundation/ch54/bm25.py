"""A small BM25 inverted index for the chapter 18 hybrid-retrieval lab."""

from __future__ import annotations

import math
import re
from collections import Counter

from embed import normalize

ALNUM_RE = re.compile(r"[a-z0-9]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def tokenize(text: str) -> list[str]:
    """Alphanumeric tokens plus Chinese character bigrams."""
    text = normalize(text)
    tokens = ALNUM_RE.findall(text)
    cjk = "".join(CJK_RE.findall(text))
    if len(cjk) == 1:
        tokens.append(cjk)
    else:
        tokens.extend(cjk[index : index + 2] for index in range(len(cjk) - 1))
    return tokens


class BM25Index:
    """BM25 with an inverted index (term -> document -> term frequency)."""

    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        if not docs:
            raise ValueError("BM25Index needs at least one document")
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.doc_len = [len(tokenize(doc)) for doc in docs]
        self.avgdl = sum(self.doc_len) / len(self.doc_len)
        self.postings: dict[str, dict[int, int]] = {}
        for doc_id, doc in enumerate(docs):
            for token in tokenize(doc):
                bucket = self.postings.setdefault(token, {})
                bucket[doc_id] = bucket.get(doc_id, 0) + 1
        self.n_docs = len(docs)

    def idf(self, token: str) -> float:
        df = len(self.postings.get(token, {}))
        return math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)

    def score_one(self, query_tokens: list[str], doc_id: int) -> float:
        score = 0.0
        length = self.doc_len[doc_id]
        for token in query_tokens:
            tf = self.postings.get(token, {}).get(doc_id, 0)
            if tf == 0:
                continue
            denominator = tf + self.k1 * (1.0 - self.b + self.b * length / self.avgdl)
            score += self.idf(token) * tf * (self.k1 + 1.0) / denominator
        return score

    def scores(self, query: str) -> list[float]:
        query_tokens = tokenize(query)
        return [self.score_one(query_tokens, doc_id) for doc_id in range(self.n_docs)]

    def score_text(self, query: str, doc: str) -> float:
        """Score an arbitrary document with this index's train-fit IDF/avgdl.

        This is what lets the reranker use the same BM25 statistics on train,
        validation, and test candidates without rebuilding an index over the
        evaluation split.
        """
        query_tokens = tokenize(query)
        doc_tokens = tokenize(doc)
        term_freq = Counter(doc_tokens)
        length = len(doc_tokens)
        score = 0.0
        for token in query_tokens:
            if token not in self.postings:
                continue
            tf = term_freq.get(token, 0)
            if tf == 0:
                continue
            denominator = tf + self.k1 * (1.0 - self.b + self.b * length / self.avgdl)
            score += self.idf(token) * tf * (self.k1 + 1.0) / denominator
        return score

    def search(self, query: str, k: int = 50, exclude: int | None = None) -> list[int]:
        scores = self.scores(query)
        if exclude is not None:
            scores[exclude] = -math.inf
        take = k + 1 if exclude is not None else k
        if take >= len(scores):
            order = sorted(range(len(scores)), key=lambda index: (-scores[index], index))
        else:
            candidates = sorted(range(len(scores)), key=lambda index: -scores[index])[:take]
            order = [index for index in candidates if scores[index] > -math.inf]
        if exclude is not None:
            order = [index for index in order if index != exclude]
        return order[:k]
