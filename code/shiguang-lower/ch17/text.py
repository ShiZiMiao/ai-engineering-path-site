"""Character-level text helpers used by the chapter 17 labs."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable

PAD = "<pad>"
UNK = "<unk>"
SPECIALS = (PAD, UNK)


def normalize(text: str) -> str:
    """Lowercase, NFKC-normalize, and keep letters, digits, and CJK chars."""
    text = unicodedata.normalize("NFKC", text).lower()
    keep: list[str] = []
    for char in text:
        if char.isalnum() or "\u4e00" <= char <= "\u9fff":
            keep.append(char)
    return "".join(keep)


def listing_text(title: str, desc: str) -> str:
    """The model input for one listing: title and description, concatenated."""
    return f"{title}。{desc}"


def build_vocab(texts: Iterable[str]) -> dict[str, int]:
    chars = sorted({char for text in texts for char in normalize(text)})
    vocab = {special: index for index, special in enumerate(SPECIALS)}
    for char in chars:
        vocab[char] = len(vocab)
    return vocab


def encode(text: str, vocab: dict[str, int], max_len: int = 64) -> list[int]:
    ids = [vocab.get(char, vocab[UNK]) for char in normalize(text)[:max_len]]
    if not ids:
        ids = [vocab[UNK]]
    return ids + [vocab[PAD]] * (max_len - len(ids))


def char_ngrams(text: str, n: int = 2) -> set[str]:
    chars = normalize(text)
    if len(chars) < n:
        return {chars} if chars else set()
    return {chars[index : index + n] for index in range(len(chars) - n + 1)}


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)
