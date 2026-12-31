"""第 11 章：同 tokenizer 的 bigram/trigram 加一平滑基线。

它不训练神经网络，只统计相邻 token；用来回答“10M 小 GPT 是否真的
比一个便宜基线更好”，而不是拿不同 tokenizer 的 ppl 直接比。
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Sequence


def _sequences(inputs: Sequence[Sequence[int]], pad_id: int) -> list[list[int]]:
    out: list[list[int]] = []
    for row in inputs:
        seq = [int(token) for token in row if int(token) != pad_id]
        if seq:
            out.append(seq)
    return out


def ngram_ppl(
    train_sequences: Sequence[Sequence[int]],
    val_sequences: Sequence[Sequence[int]],
    vocab_size: int,
    n: int = 2,
    alpha: float = 1.0,
) -> float:
    if n < 2:
        raise ValueError("n 至少为 2")
    counts: dict[tuple[int, ...], Counter[int]] = defaultdict(Counter)
    context_counts: Counter[tuple[int, ...]] = Counter()
    for seq in train_sequences:
        for index in range(n - 1, len(seq)):
            context = tuple(seq[index - n + 1 : index])
            token = seq[index]
            counts[context][token] += 1
            context_counts[context] += 1
    total_logp = 0.0
    total_tokens = 0
    for seq in val_sequences:
        for index in range(n - 1, len(seq)):
            context = tuple(seq[index - n + 1 : index])
            token = seq[index]
            numerator = counts[context].get(token, 0) + alpha
            denominator = context_counts.get(context, 0) + alpha * vocab_size
            total_logp += math.log(numerator / denominator)
            total_tokens += 1
    if total_tokens == 0:
        raise ValueError("验证集没有有效 token")
    return math.exp(min(-total_logp / total_tokens, 700.0))


def baseline_report(
    train_inputs: Sequence[Sequence[int]],
    val_inputs: Sequence[Sequence[int]],
    vocab_size: int,
    pad_id: int,
) -> dict[str, float]:
    train = _sequences(train_inputs, pad_id)
    val = _sequences(val_inputs, pad_id)
    return {
        "bigram_ppl": ngram_ppl(train, val, vocab_size, n=2),
        "trigram_ppl": ngram_ppl(train, val, vocab_size, n=3),
    }
