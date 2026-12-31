"""第 9 章：一个可训练、可 encode/decode 的经典 BPE 教学实现。

它不是生产级 tokenizer：只在本章单空格语料上保证可逆，不做 Unicode
规范化、不做 byte-level 回退、不做并行训练。生产项目用 `tokenizers`、
SentencePiece 或模型自带的 tokenizer。
"""

from __future__ import annotations

from collections import Counter
from typing import Sequence

SPECIAL_TOKENS: tuple[str, ...] = ("<pad>", "<unk>", "<bos>", "<eos>")
END_OF_WORD = "</w>"


def _merge_symbols(symbols: Sequence[str], pair: tuple[str, str]) -> list[str]:
    """把 symbols 里所有相邻的 pair 合并成一个新符号。"""
    merged: list[str] = []
    index = 0
    while index < len(symbols):
        if index + 1 < len(symbols) and (symbols[index], symbols[index + 1]) == pair:
            merged.append(symbols[index] + symbols[index + 1])
            index += 2
        else:
            merged.append(symbols[index])
            index += 1
    return merged


def _merge_word(word: tuple[str, ...], pair: tuple[str, str]) -> tuple[str, ...]:
    """对单词内的符号序列做一次合并，返回新单词。"""
    return tuple(_merge_symbols(word, pair))


def count_pairs(word_freqs: Counter[tuple[str, ...]]) -> Counter[tuple[str, str]]:
    """统计相邻符号对，按词频加权。"""
    pairs: Counter[tuple[str, str]] = Counter()
    for word, freq in word_freqs.items():
        for left, right in zip(word, word[1:]):
            pairs[(left, right)] += freq
    return pairs


class BPETokenizer:
    """经典 BPE：从字符开始，反复合并最高频相邻对。"""

    def __init__(self) -> None:
        self.itos: list[str] = list(SPECIAL_TOKENS)
        self.stoi: dict[str, int] = {token: index for index, token in enumerate(self.itos)}
        self.merges: list[tuple[str, str]] = []

    def __len__(self) -> int:
        return len(self.itos)

    @property
    def unk_id(self) -> int:
        return self.stoi["<unk>"]

    def train(
        self,
        corpus: Sequence[str],
        vocab_size: int = 300,
        min_frequency: int = 2,
    ) -> "BPETokenizer":
        """在语料上训练；同频 pair 按字符串序最小者优先，保证可复现。"""
        word_freqs: Counter[tuple[str, ...]] = Counter(
            tuple(word) + (END_OF_WORD,) for text in corpus for word in text.split()
        )
        initial = set(SPECIAL_TOKENS)
        for word in word_freqs:
            initial.update(word)
        self.itos = list(SPECIAL_TOKENS) + sorted(initial - set(SPECIAL_TOKENS))
        self.stoi = {token: index for index, token in enumerate(self.itos)}
        self.merges = []

        while len(self.itos) < vocab_size:
            pairs = count_pairs(word_freqs)
            if not pairs:
                break
            best, frequency = min(pairs.items(), key=lambda item: (-item[1], item[0]))
            if frequency < min_frequency:
                break
            self.merges.append(best)
            new_token = best[0] + best[1]
            if new_token not in self.stoi:
                self.stoi[new_token] = len(self.itos)
                self.itos.append(new_token)

            new_freqs: Counter[tuple[str, ...]] = Counter()
            for word, freq in word_freqs.items():
                new_freqs[_merge_word(word, best)] += freq
            word_freqs = new_freqs
        return self

    def tokenize(self, text: str) -> list[str]:
        """按学习到的合并顺序切分；未登录字符保留原样，由 encode 映射到 unk。"""
        tokens: list[str] = []
        for word in text.split():
            symbols = list(word) + [END_OF_WORD]
            for pair in self.merges:
                symbols = _merge_symbols(symbols, pair)
            tokens.extend(symbols)
        return tokens

    def encode(self, text: str) -> list[int]:
        """文本 -> id；词表外字符映射到 `<unk>`。"""
        return [self.stoi.get(token, self.unk_id) for token in self.tokenize(text)]

    def decode(self, ids: Sequence[int]) -> str:
        """id -> 文本；跳过 special tokens，把 `</w>` 还原成空格。"""
        tokens: list[str] = []
        for token_id in ids:
            if 0 <= token_id < len(self.itos):
                token = self.itos[token_id]
                if token not in SPECIAL_TOKENS:
                    tokens.append(token)
        return "".join(tokens).replace(END_OF_WORD, " ").strip()

    def merges_preview(self, limit: int = 8) -> list[str]:
        """给 CLI/正文用的合并表预览。"""
        return [f"{left} + {right} -> {left}{right}" for left, right in self.merges[:limit]]
