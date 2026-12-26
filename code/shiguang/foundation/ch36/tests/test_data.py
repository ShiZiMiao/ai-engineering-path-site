"""数据口径测试：行数、切分、指纹与重复计数。"""

from __future__ import annotations

from artifacts import data_fingerprint
from data import load_data
from p1config import SEED


def test_raw_and_split(dataset):
    raw, splits = dataset
    assert raw.shape == (5_000, 15)
    assert raw["listing_id"].nunique() == 4_950
    assert len(raw) - raw["listing_id"].nunique() == 50
    assert (len(splits.train), len(splits.val), len(splits.test)) == (3472, 736, 742)
    assert 0.30 <= raw["sold_price"].notna().mean() <= 0.40
    assert 0.04 <= raw["risk_label"].mean() <= 0.06


def test_fingerprint_is_deterministic():
    raw_a, _ = load_data(SEED)
    raw_b, _ = load_data(SEED)
    assert data_fingerprint(raw_a) == data_fingerprint(raw_b)
    assert len(data_fingerprint(raw_a)) == 64
