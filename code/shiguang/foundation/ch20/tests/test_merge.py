from __future__ import annotations

import pandas as pd
import pytest

from clean import clean_orders
from load import load_orders, load_products
from merge_demo import attach_products, compare_inner_left, summarize_by_category


def test_join_counts() -> None:
    clean, _ = clean_orders(load_orders())
    products = load_products()
    inner, left = compare_inner_left(clean, products)

    assert len(clean) == 56
    assert len(inner) == 54
    assert len(left) == 56
    assert left["_merge"].value_counts().to_dict() == {
        "both": 54,
        "left_only": 2,
        "right_only": 0,
    }
    assert set(left.loc[left["_merge"] == "left_only", "item_id"]) == {"SP099"}


def test_validate_many_to_one_catches_duplicate_products() -> None:
    clean, _ = clean_orders(load_orders())
    duplicated_products = pd.DataFrame(
        {"item_id": ["SP001", "SP001"], "category": ["数码", "数码"]}
    )
    with pytest.raises(pd.errors.MergeError):
        attach_products(clean, duplicated_products)


def test_category_summary() -> None:
    clean, _ = clean_orders(load_orders())
    merged = attach_products(clean, load_products())
    summary = summarize_by_category(merged).set_index("category")

    assert summary.loc["数码", "gmv"] == pytest.approx(5760.0)
    assert summary.loc["生活用品", "gmv"] == pytest.approx(610.0)
    assert summary.loc["图书", "gmv"] == pytest.approx(100.0)
    assert summary.loc["家具", "gmv"] == pytest.approx(1440.0)
    assert summary.loc["未匹配", "gmv"] == pytest.approx(150.0)
    assert summary["gmv"].sum() == pytest.approx(8060.0)


def test_category_summary_uses_all_cleaned_rows() -> None:
    clean, _ = clean_orders(load_orders())
    merged = attach_products(clean, load_products())
    summary = summarize_by_category(merged).set_index("category")

    assert summary.loc["数码", "lines"] == 20
    assert summary.loc["生活用品", "lines"] == 14
    assert summary.loc["图书", "lines"] == 7
    assert summary.loc["家具", "lines"] == 13
    assert summary.loc["未匹配", "lines"] == 2
    assert summary["lines"].sum() == 56
    assert summary["line_share"].sum() == pytest.approx(1.0)
    assert summary.loc["未匹配", "line_share"] == pytest.approx(2 / 56)
