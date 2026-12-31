from __future__ import annotations

import text


def test_normalize_keeps_chinese_latin_digits() -> None:
    assert text.normalize("K87 机械键盘，九成新！") == "k87机械键盘九成新"
    assert text.normalize("  Type-C 线  ") == "typec线"


def test_vocab_and_encode() -> None:
    vocab = text.build_vocab(["机械键盘", "键盘腕托"])
    assert vocab[text.PAD] == 0
    assert vocab[text.UNK] == 1
    ids = text.encode("机械键盘", vocab, max_len=6)
    assert len(ids) == 6
    assert ids[-2:] == [0, 0]
    assert text.encode("", vocab, max_len=4)[0] == vocab[text.UNK]


def test_char_ngrams_and_jaccard() -> None:
    left = text.char_ngrams("机械键盘")
    right = text.char_ngrams("机械键盘")
    assert text.jaccard(left, right) == 1.0
    assert text.jaccard(text.char_ngrams("机械键盘"), text.char_ngrams("键盘腕托")) < 1.0
    assert text.jaccard(set(), right) == 0.0
