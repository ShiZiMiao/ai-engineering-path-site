"""数据口径测试：360 行、100 正例、216/72/72。"""

from __future__ import annotations

from data import clip_stats, load_data, make_toy_interaction


def test_data_facts() -> None:
    df, train, val, test = load_data()
    assert len(df) == 360
    assert df["listing_id"].nunique() == 360
    assert int(df["is_deep_discount"].sum()) == 100
    assert (len(train), len(val), len(test)) == (216, 72, 72)


def test_clip_stats_non_negative() -> None:
    stats = clip_stats()
    assert stats["clip_hits"] >= 0
    assert stats["at_floor"] >= 0
    assert stats["at_ceiling"] >= 0


def test_toy_interaction_shape() -> None:
    x, y = make_toy_interaction()
    assert x.shape == (120, 2)
    assert y.shape == (120,)
    assert set(y.tolist()) == {0, 1}
