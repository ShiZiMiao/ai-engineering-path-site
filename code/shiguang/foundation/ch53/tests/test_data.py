from __future__ import annotations

from collections import Counter

import data


def test_counts_and_ids() -> None:
    listings, families = data.make_dataset()
    assert len(listings) == 400
    assert len(families) == 100
    assert len({item.listing_id for item in listings}) == 400
    assert len({item.family_id for item in listings}) == 100
    assert listings[0].listing_id == "SM0001"
    assert listings[-1].listing_id == "SM0400"
    assert families[0].family_id == "FAM001"
    assert families[-1].family_id == "FAM100"
    assert Counter(item.category for item in families) == {
        "数码": 25,
        "图书": 25,
        "生活用品": 25,
        "家具": 25,
    }


def test_each_family_has_four_unique_titles() -> None:
    _, families = data.make_dataset()
    for family in families:
        assert len(family.listings) == 4
        titles = [item.title for item in family.listings]
        assert len(set(titles)) == 4
        for listing in family.listings:
            assert listing.title
            assert listing.desc
            assert listing.condition in data.CONDITIONS


def test_main_and_accessory_counts() -> None:
    _, families = data.make_dataset()
    assert sum(1 for family in families if family.is_accessory == 0) == 80
    assert sum(1 for family in families if family.is_accessory == 1) == 20
    pairs = [family for family in families if family.is_accessory == 0 and family.confusable_with]
    assert len(pairs) == 20


def test_family_split_is_60_20_20_and_keeps_pairs() -> None:
    listings, families = data.make_dataset()
    mapping = data.family_split(families)
    counts = Counter(mapping.values())
    assert counts == {"train": 60, "val": 20, "test": 20}
    for split in ("train", "val", "test"):
        split_families = {item.family_id for item in data.family_select(listings, mapping, split)}
        assert len(split_families) == counts[split]
        assert len(data.family_select(listings, mapping, split)) == counts[split] * 4
    for family in families:
        if family.confusable_with:
            assert mapping[family.family_id] == mapping[family.confusable_with]


def test_item_split_leaks_families() -> None:
    listings, _ = data.make_dataset()
    mapping = data.item_split(listings)
    counts = Counter(mapping.values())
    assert counts == {"train": 240, "val": 80, "test": 80}
    train_families = {item.family_id for item in data.select_split(listings, mapping, "train")}
    test_families = {item.family_id for item in data.select_split(listings, mapping, "test")}
    assert train_families & test_families


def test_positive_pairs_per_family() -> None:
    listings, _ = data.make_dataset()
    train = listings[:240]
    pairs = data.positive_pairs(train)
    by_family = Counter()
    for left, right in pairs:
        assert left.family_id == right.family_id
        by_family[left.family_id] += 1
    assert set(by_family.values()) == {6}
