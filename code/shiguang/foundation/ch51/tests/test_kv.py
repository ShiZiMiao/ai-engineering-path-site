from __future__ import annotations

import kvlab


def test_cache_matches_uncached() -> None:
    rows, identical = kvlab.run([16, 32], seed=1503)
    assert identical
    assert [row.length for row in rows] == [16, 32]


def test_counts_follow_the_formula() -> None:
    rows, _ = kvlab.run([64], seed=1503)
    row = rows[0]
    assert row.uncached_total == 64 * 65 // 2
    assert row.cached_total == 64
    assert row.ratio == 32.5


def test_kv_bytes_example() -> None:
    assert (
        kvlab.kv_bytes(layers=24, d_model=896, seq=2048, batch=1, bytes_per_value=2) == 176_160_768
    )
