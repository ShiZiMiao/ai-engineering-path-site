from __future__ import annotations

import pytest

from load import load_dataset


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


def test_counts(dataset) -> None:
    _, report = dataset
    assert report["raw_rows"] == 60
    assert report["clean_rows"] == 56
    assert report["orders"] == 44
    assert report["products"] == 8
    assert report["amount_lines"] == 39
    assert report["missing_amount_completed"] == 5
    assert report["gmv"] == pytest.approx(8060.0)


def test_status_counts(dataset) -> None:
    _, report = dataset
    assert report["order_status"] == {"已完成": 32, "已取消": 6, "退款中": 4, "未知": 2}
    assert report["line_status"] == {"已完成": 44, "已取消": 6, "退款中": 4, "未知": 2}


def test_order_structure(dataset) -> None:
    _, report = dataset
    assert report["order_structure"] == {
        "orders": 44,
        "completed_orders": 32,
        "completed_lines": 44,
        "double_line_orders": 12,
        "double_line_completed": 12,
        "extra_completed_lines": 12,
        "lines": 56,
    }
    assert report["order_completed_rate"] == pytest.approx(32 / 44)
    assert report["line_completed_rate"] == pytest.approx(44 / 56)
    assert report["amount_line_share"] == pytest.approx(39 / 56)


def test_two_by_two(dataset) -> None:
    _, report = dataset
    assert report["two_by_two"] == {
        "digital_completed": 16,
        "digital_not": 4,
        "digital_total": 20,
        "non_digital_completed": 28,
        "non_digital_not": 8,
        "non_digital_total": 36,
        "total_completed": 44,
        "total_not": 12,
        "total": 56,
        "matched_non_digital_completed": 26,
        "matched_non_digital_total": 34,
    }


def test_category_counts(dataset) -> None:
    _, report = dataset
    assert report["category_counts"] == {
        "数码": 20,
        "家具": 13,
        "生活用品": 14,
        "图书": 7,
        "未匹配": 2,
    }


def test_amount_summary(dataset) -> None:
    _, report = dataset
    amount = report["amount"]
    assert amount["n"] == 39
    assert amount["sum"] == pytest.approx(8060.0)
    assert amount["mean"] == pytest.approx(206.6667, abs=1e-3)
    assert amount["median"] == pytest.approx(150.0)
    assert amount["q1"] == pytest.approx(62.5)
    assert amount["q3"] == pytest.approx(240.0)
    assert amount["iqr"] == pytest.approx(177.5)
    assert amount["std_sample"] == pytest.approx(233.45, abs=0.02)
    assert amount["std_pop"] == pytest.approx(230.44, abs=0.02)


def test_sp099_amount_is_inside_39_rows(dataset) -> None:
    lines, _ = dataset
    sp099 = lines.loc[lines["item_id"].eq("SP099")]
    assert len(sp099) == 2
    assert sp099["amount"].sum() == pytest.approx(150.0)
    assert sp099["status"].eq("已完成").all()
