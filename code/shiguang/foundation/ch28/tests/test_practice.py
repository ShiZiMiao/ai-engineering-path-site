from __future__ import annotations

import pandas as pd
import pytest
from practice import (
    todo_check_split,
    todo_clean_aliases,
    todo_encode_condition,
    todo_lag_feature,
    todo_missing_report,
    todo_simple_agreement,
    todo_target_leak_check,
    todo_text_features,
    todo_time_features,
)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_clean_aliases() -> None:
    df = pd.DataFrame({"condition": ["9成新"], "has_box": ["Y"], "switch_type": ["红轴 "]})
    out = todo_clean_aliases(df)
    assert out.loc[0, "condition"] == "九成新"
    assert out.loc[0, "has_box"] == "是"
    assert out.loc[0, "switch_type"] == "红轴"


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_missing_report() -> None:
    df = pd.DataFrame({"a": [1, None], "b": [None, None]})
    report = todo_missing_report(df)
    assert report["a"] == 1
    assert report["b"] == 2


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_encode_condition() -> None:
    out = todo_encode_condition(pd.Series(["八成新", "九成新", "全新"]))
    assert out.tolist() == [0, 1, 2]


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_time_features() -> None:
    df = pd.DataFrame({"listed_at": ["2024-01-01", "2024/2/3"]})
    out = todo_time_features(df)
    assert {"listed_month", "listed_weekday", "days_since_start"} <= set(out.columns)


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_text_features() -> None:
    df = pd.DataFrame({"title": ["九成新红轴 箱说齐全", "全新 限量配色"]})
    out = todo_text_features(df)
    assert "title_len" in out.columns
    assert out.shape[1] >= 3


@pytest.mark.skip(reason="练习默认 skip；填完 TODO 后去掉")
def test_todo_check_split() -> None:
    train = pd.DataFrame(
        {"listed_at_parsed": pd.to_datetime(["2024-01-01", "2024-01-02"])},
        index=[0, 1],
    )
    val = pd.DataFrame(
        {"listed_at_parsed": pd.to_datetime(["2024-02-01", "2024-02-02"])},
        index=[2, 3],
    )
    test = pd.DataFrame(
        {"listed_at_parsed": pd.to_datetime(["2024-03-01", "2024-03-02"])},
        index=[4, 5],
    )
    assert todo_check_split(train, val, test) is True


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_todo_lag_feature() -> None:
    df = pd.DataFrame(
        {
            "listed_at_parsed": pd.to_datetime(
                [
                    "2024-01-01",
                    "2024-01-02",
                    "2024-01-03",
                    "2024-01-04",
                    "2024-01-05",
                    "2024-01-06",
                    "2024-01-31",
                ]
            ),
            "switch_type": ["红轴"] * 7,
            "sold_price": [100.0, 110.0, 120.0, 130.0, 140.0, 150.0, 160.0],
        }
    )
    out = todo_lag_feature(df, window=30)
    assert "lag_mean_30" in out.columns
    first_day = out.loc[out["listed_at_parsed"] == pd.Timestamp("2024-01-01")]
    assert first_day["lag_mean_30"].isna().all()
    # 1/31 的 30D 右闭窗口是 (1/01, 1/31]，含 1/02–1/06 共 5 天，不含 1/01。
    last_day = out.loc[out["listed_at_parsed"] == pd.Timestamp("2024-01-31")]
    assert last_day["lag_mean_30"].iloc[0] == pytest.approx(130.0)


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_todo_simple_agreement() -> None:
    a = pd.Series(["好", "好", "差"])
    b = pd.Series(["好", "差", "差"])
    assert todo_simple_agreement(a, b) == pytest.approx(2 / 3)


@pytest.mark.skip(reason="L3 练习默认 skip；填完 TODO 后去掉")
def test_todo_target_leak_check() -> None:
    fields = todo_target_leak_check(pd.DataFrame({"sold_price": [100]}))
    assert len(fields) >= 3
