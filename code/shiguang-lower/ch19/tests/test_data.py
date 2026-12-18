from __future__ import annotations

from collections import Counter

import numpy as np
import torch

from config import candidate_captions, load_config
from data import build_ocr_rows, build_rows
from textenc import TextEncoder, build_vocab, encode_text


def test_main_dataset_counts_and_split() -> None:
    config = load_config()
    rows = build_rows(config)
    assert len(rows) == 480
    assert len({row["combo_id"] for row in rows}) == 24
    assert dict(Counter(row["split"] for row in rows)) == {
        "train": 360,
        "val": 60,
        "test": 60,
    }
    assert Counter(row["combo_id"] for row in rows).most_common(1)[0][1] == 20
    train_combos = {row["combo_id"] for row in rows if row["split"] == "train"}
    test_combos = {row["combo_id"] for row in rows if row["split"] == "test"}
    assert not train_combos & test_combos
    for row in rows[:20]:
        assert row["caption"] == f"{row['color']}{row['category']}，{row['condition']}"


def test_confound_red_is_keyboard_only_in_train() -> None:
    config = load_config()
    rows = build_rows(config, confound=True)
    assert len(rows) == 480
    assert sum(row["split"] == "train" for row in rows) == 360
    train_red = {
        row["category"] for row in rows if row["split"] == "train" and row["color"] == "红色"
    }
    assert train_red == {"键盘"}


def test_candidate_captions_are_unique() -> None:
    config = load_config()
    captions = candidate_captions(config, 1)
    assert len(captions) == 24
    assert len({item["text"] for item in captions}) == 24


def test_ocr_split_counts() -> None:
    config = load_config()
    rows = build_ocr_rows(config)
    assert len(rows) == 108
    assert dict(Counter(row["split"] for row in rows)) == {
        "train": 60,
        "val": 30,
        "test": 18,
    }
    test = [row for row in rows if row["split"] == "test"]
    assert dict(Counter(row["text"] for row in test)) == {"K87": 6, "B12": 6, "199": 6}


def test_text_encoder_shape_and_normalization() -> None:
    vocab = build_vocab(["红色键盘，九成新", "一张蓝色耳机的照片"])
    tokens = torch.tensor([encode_text("红色键盘，九成新", vocab)] * 4, dtype=torch.long)
    model = TextEncoder(len(vocab), embed_dim=16)
    out = model(tokens)
    assert out.shape == (4, 16)
    assert torch.allclose(out.norm(dim=1), torch.ones(4), atol=1e-5)


def test_recall_at_k_perfect() -> None:
    from metrics import recall_at_k

    sim = np.eye(3, dtype=np.float32)
    assert recall_at_k(sim, 1) == 1.0
    shifted = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    assert recall_at_k(shifted, 1) == 0.0
