from __future__ import annotations

from data import SummaryDoc
from tasks import (
    decode_bio,
    evaluate_summary,
    extractive_summary,
    rouge_l,
    sentence_split,
    span_micro_f1,
    span_prf_per_type,
)


def test_decode_bio() -> None:
    tags = ["B-ORDER_ID", "I-ORDER_ID", "O", "B-TIME"]
    assert decode_bio(tags) == [(0, 2, "ORDER_ID"), (3, 4, "TIME")]


def test_decode_bio_orphan_i() -> None:
    assert decode_bio(["I-TIME", "I-TIME"]) == [(0, 2, "TIME")]


def test_span_micro_f1() -> None:
    gold = [(0, 2, "ORDER_ID"), (3, 4, "TIME")]
    assert span_micro_f1(gold, gold)["f1"] == 1.0
    partial = span_micro_f1(gold, [(0, 2, "ORDER_ID")])
    assert partial["tp"] == 1
    assert partial["fn"] == 1
    assert 0 < partial["f1"] < 1


def test_span_per_type() -> None:
    gold = [(0, 2, "ORDER_ID"), (3, 4, "TIME")]
    per_type = span_prf_per_type(gold, gold)
    assert set(per_type) == {"ORDER_ID", "TIME"}
    assert all(row["f1"] == 1.0 for row in per_type.values())


def test_rouge_l() -> None:
    assert rouge_l("abc", "abc")["f1"] == 1.0
    assert rouge_l("abc", "xyz")["f1"] == 0.0
    partial = rouge_l("abcd", "abef")
    assert 0 < partial["f1"] < 1


def test_sentence_split() -> None:
    assert sentence_split("a。b！c？") == ["a。", "b！", "c？"]


def test_extractive_summary() -> None:
    doc = SummaryDoc(
        sentences=(
            "订单 SP0001 的机械键盘昨天到货。",
            "买家说按键失灵，已经试过清理和检查。",
            "买家想申请退款。",
            "买家补充说包装完好，没有磕碰。",
        ),
        reference="买家想申请退款。",
    )
    assert extractive_summary(doc, "lead") == doc.sentences[0]
    assert extractive_summary(doc, "keyword") == "买家想申请退款。"


def test_evaluate_summary() -> None:
    docs = [
        SummaryDoc(
            sentences=("第一句。", "买家想退款。"),
            reference="买家想退款。",
        )
    ]
    scores = evaluate_summary(docs, "keyword")
    assert 0 <= scores["f1"] <= 1
    assert scores["f1"] > 0
