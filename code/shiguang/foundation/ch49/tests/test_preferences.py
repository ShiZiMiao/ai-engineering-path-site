from __future__ import annotations

import random

from features import FEATURE_NAMES, fact_ok, feature_vector, format_ok, utility
from preferences import build_items, generate_pairs, make_candidate


def test_build_items_has_unique_ids_and_four_tasks() -> None:
    items = build_items(12, seed=2061)
    assert len(items) == 12
    assert len({item.prompt_id for item in items}) == 12
    assert {item.task_type for item in items} == {
        "title_rewrite",
        "selling_points",
        "desc_compress",
        "tone_rewrite",
    }
    assert all(item.points for item in items)


def test_pairs_split_and_noise_are_clean() -> None:
    items, pairs = generate_pairs(30, gen_seed=2061, split_seed=2062, label_noise=0.08)
    assert len(items) == 30
    assert len(pairs) == 30
    split_counts = {"train": 0, "val": 0, "test": 0}
    prompt_splits: dict[str, str] = {}
    for pair in pairs:
        split_counts[str(pair["split"])] += 1
        prompt_id = str(pair["prompt_id"])
        assert prompt_id not in prompt_splits
        prompt_splits[prompt_id] = str(pair["split"])
        if pair["split"] != "train":
            assert pair["noise_flipped"] is False
    assert split_counts == {"train": 24, "val": 3, "test": 3}


def test_candidate_factuality_and_format() -> None:
    item = build_items(1, seed=2061)[0]
    rng = random.Random(0)
    good = make_candidate(item, "good", rng)
    stuffed = make_candidate(item, "stuffed", rng)
    wrong_format = make_candidate(item, "wrong_format", rng)
    assert fact_ok(item.task_type, item.prompt, good)
    assert not fact_ok(item.task_type, item.prompt, stuffed)
    assert not format_ok(item.task_type, wrong_format)


def test_feature_vector_does_not_include_factuality() -> None:
    item = build_items(1, seed=2061)[0]
    rng = random.Random(1)
    good = make_candidate(item, "good", rng)
    features = feature_vector(item.task_type, item.prompt, good)
    assert len(features) == len(FEATURE_NAMES)
    assert "fact" not in FEATURE_NAMES
    assert utility(item.task_type, item.prompt, good) > utility(
        item.task_type, item.prompt, make_candidate(item, "stuffed", rng)
    )
