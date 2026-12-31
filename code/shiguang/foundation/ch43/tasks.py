"""第 7 章任务指标：BIO 解码、span micro P/R/F1、抽取式摘要与 ROUGE-L。"""

from __future__ import annotations

import re
from typing import Iterable, Sequence

from data import ISSUE_WORDS, REQUEST_WORDS, SummaryDoc

Span = tuple[int, int, str]


def decode_bio(tags: Sequence[str]) -> list[Span]:
    """把 BIO 标签解成 span；孤立的 I- 按固定规则当作 B- 处理。"""
    spans: list[Span] = []
    start: int | None = None
    entity = ""

    def close(end: int) -> None:
        nonlocal start, entity
        if start is not None:
            spans.append((start, end, entity))
            start = None
            entity = ""

    for index, tag in enumerate(tags):
        if tag == "O":
            close(index)
        elif tag.startswith("B-"):
            close(index)
            start = index
            entity = tag[2:]
        elif tag.startswith("I-"):
            label = tag[2:]
            if start is None or entity != label:
                close(index)
                start = index
                entity = label
        else:
            raise ValueError(f"未知 BIO 标签：{tag!r}")
    close(len(tags))
    return spans


def span_micro_f1(gold_spans: Iterable[Span], pred_spans: Iterable[Span]) -> dict[str, float | int]:
    """边界与类型完全匹配才算 TP；三类实体合并统计。"""
    gold = set(gold_spans)
    pred = set(pred_spans)
    tp = len(gold & pred)
    fp = len(pred - gold)
    fn = len(gold - pred)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def span_prf_per_type(
    gold_spans: Iterable[Span], pred_spans: Iterable[Span]
) -> dict[str, dict[str, float | int]]:
    gold = list(gold_spans)
    pred = list(pred_spans)
    labels = sorted({label for _, _, label in gold} | {label for _, _, label in pred})
    return {
        label: span_micro_f1(
            [span for span in gold if span[2] == label],
            [span for span in pred if span[2] == label],
        )
        for label in labels
    }


def sentence_split(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[。！？])", text) if part.strip()]


def _score_sentence(sentence: str, position: int) -> float:
    score = 2.0 * sum(word in sentence for word in REQUEST_WORDS)
    score += sum(word in sentence for word in ISSUE_WORDS)
    return score - 0.05 * position


def extractive_summary(doc: SummaryDoc, scorer: str = "keyword") -> str:
    """lead 取首句；keyword 按请求词/关键词打分，取最高分句子。"""
    if scorer == "lead":
        return doc.sentences[0]
    if scorer != "keyword":
        raise ValueError(f"未知 scorer：{scorer!r}")
    scored = [
        (_score_sentence(sentence, index), -index, sentence)
        for index, sentence in enumerate(doc.sentences)
    ]
    return max(scored)[2]


def _lcs_length(left: str, right: str) -> int:
    previous = [0] * (len(right) + 1)
    for left_char in left:
        current = [0]
        for column, right_char in enumerate(right, start=1):
            if left_char == right_char:
                current.append(previous[column - 1] + 1)
            else:
                current.append(max(previous[column], current[-1]))
        previous = current
    return previous[-1]


def rouge_l(hypothesis: str, reference: str) -> dict[str, float]:
    """字符级 LCS 的 ROUGE-L；单参考，教学口径。"""
    if not hypothesis or not reference:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    lcs = _lcs_length(hypothesis, reference)
    precision = lcs / len(hypothesis)
    recall = lcs / len(reference)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def evaluate_summary(docs: Sequence[SummaryDoc], scorer: str) -> dict[str, float]:
    scores = [rouge_l(extractive_summary(doc, scorer), doc.reference) for doc in docs]
    count = max(len(scores), 1)
    return {
        "precision": sum(score["precision"] for score in scores) / count,
        "recall": sum(score["recall"] for score in scores) / count,
        "f1": sum(score["f1"] for score in scores) / count,
    }
