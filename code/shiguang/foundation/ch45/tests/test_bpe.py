from __future__ import annotations

from bpe import BPETokenizer


def test_first_merges_on_tiny_corpus() -> None:
    tokenizer = BPETokenizer()
    tokenizer.train(
        ["机械键盘 机械键盘 机械键盘 蓝牙键盘 蓝牙耳机"],
        vocab_size=16,
        min_frequency=2,
    )
    assert tokenizer.merges[:4] == [
        ("盘", "</w>"),
        ("键", "盘</w>"),
        ("机", "械"),
        ("机械", "键盘</w>"),
    ]
    assert len(tokenizer) == 16


def test_round_trip_on_space_separated_text() -> None:
    tokenizer = BPETokenizer()
    tokenizer.train(
        [
            "K87 87 键机械键盘 九成新 青轴 箱说全 RGB 背光",
            "机械键盘 蓝牙耳机 不粘锅",
        ],
        vocab_size=48,
        min_frequency=1,
    )
    text = "K87 87 键机械键盘 九成新 青轴 箱说全 RGB 背光"
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_unknown_character_maps_to_unk() -> None:
    tokenizer = BPETokenizer()
    tokenizer.train(["机械键盘"], vocab_size=16, min_frequency=1)
    ids = tokenizer.encode("龘")
    assert tokenizer.unk_id in ids


def test_empty_text() -> None:
    tokenizer = BPETokenizer()
    tokenizer.train(["机械键盘"], vocab_size=16, min_frequency=1)
    assert tokenizer.encode("") == []
    assert tokenizer.decode([]) == ""
