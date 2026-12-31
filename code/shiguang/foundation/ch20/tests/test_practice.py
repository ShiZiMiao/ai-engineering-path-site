from __future__ import annotations

import pandas as pd
import pytest

import clean
import load
import merge_demo
import practice

SKIP = pytest.mark.skip(reason="练习起点：完成对应的 practice.py TODO 后去掉这一行")


@SKIP
def test_practice_normalize_keys() -> None:
    raw = load.load_orders()
    expected = clean.normalize_keys(raw)
    actual = practice.normalize_keys(raw)
    pd.testing.assert_frame_equal(actual, expected)


@SKIP
def test_practice_parse_numbers() -> None:
    raw = load.load_orders()
    expected = raw.copy()
    expected["unit_price"] = clean.parse_money(expected["unit_price"])
    expected["quantity"] = clean.parse_quantity(expected["quantity"])
    actual = practice.parse_numbers(raw)
    pd.testing.assert_frame_equal(actual, expected)


@SKIP
def test_practice_clean_orders() -> None:
    raw = load.load_orders()
    expected_df, expected_report = clean.clean_orders(raw)
    actual_df, actual_report = practice.clean_orders(raw)
    pd.testing.assert_frame_equal(actual_df, expected_df)
    assert actual_report == expected_report


@SKIP
def test_practice_summarize_by_category() -> None:
    clean_df, _ = clean.clean_orders(load.load_orders())
    merged = merge_demo.attach_products(clean_df, load.load_products())
    expected = merge_demo.summarize_by_category(merged)
    actual = practice.summarize_by_category(clean_df, load.load_products())
    pd.testing.assert_frame_equal(actual, expected)
