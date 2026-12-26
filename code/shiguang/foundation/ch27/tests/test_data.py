from __future__ import annotations

import numpy as np
import pytest
from data import make_listings


def test_shapes_and_ranges() -> None:
    table = make_listings()
    assert len(table["listing_id"]) == 120
    assert table["listing_id"][0] == "K0001"
    assert table["listing_id"][-1] == "K0120"
    assert table["listed_price"].min() >= 180
    assert table["listed_price"].max() <= 420
    assert table["sold_price"].min() >= 30
    assert table["sold_price"].max() <= 500


def test_deterministic_with_same_seed() -> None:
    first = make_listings(seed=42)
    second = make_listings(seed=42)
    for key in ("listing_id", "listed_price", "sold_price"):
        assert np.array_equal(first[key], second[key])


def test_different_seed_changes_prices() -> None:
    first = make_listings(seed=42)
    second = make_listings(seed=7)
    assert not np.array_equal(first["listed_price"], second["listed_price"])


def test_invalid_size() -> None:
    with pytest.raises(ValueError):
        make_listings(0)
