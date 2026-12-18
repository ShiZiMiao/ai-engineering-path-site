"""Tests for the BM25 index."""

from __future__ import annotations

import pytest

from bm25 import BM25Index, tokenize


def test_tokenize_keeps_model_tokens_and_chinese_bigrams() -> None:
    tokens = tokenize("K87 机械键盘 黑色")
    assert "k87" in tokens
    assert "机械" in tokens
    assert "键盘" in tokens


def test_bm25_ranks_exact_model_match_first() -> None:
    docs = [
        "K87 机械键盘 黑色 九成新",
        "无线鼠标 黑色 九成新",
        "键盘腕托 灰色 硅胶",
    ]
    index = BM25Index(docs)
    order = index.search("K87 机械键盘", k=3)
    assert order[0] == 0
    assert index.score_one(tokenize("K87"), 0) > index.score_one(tokenize("K87"), 2)


def test_bm25_exclude_removes_self() -> None:
    index = BM25Index(["机械键盘 黑色", "机械键盘 银色", "无线鼠标"])
    order = index.search("机械键盘 黑色", k=2, exclude=0)
    assert 0 not in order
    assert len(order) == 2


def test_score_text_matches_score_one_on_train_doc() -> None:
    docs = ["K87 机械键盘 黑色", "无线鼠标 黑色"]
    index = BM25Index(docs)
    query = "K87 机械键盘"
    assert index.score_text(query, docs[0]) == pytest.approx(index.score_one(tokenize(query), 0))
