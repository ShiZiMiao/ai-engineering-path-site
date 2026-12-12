from __future__ import annotations

import features
import pandas as pd
import pytest
from data import make_listings
from quality import clean_for_modeling, time_split


def _splits():
    cleaned, _ = clean_for_modeling(make_listings())
    return time_split(cleaned)


def _train_fit(train: pd.DataFrame) -> pd.DataFrame:
    return train.loc[~train["is_anomaly"]]


def test_feature_matrix_has_no_missing() -> None:
    train, _, _ = _splits()
    params = features.fit_features(_train_fit(train))
    X = features.apply_features(_train_fit(train), params)
    assert int(X.isna().sum().sum()) == 0


def test_no_id_or_label_in_features() -> None:
    train, _, _ = _splits()
    params = features.fit_features(_train_fit(train))
    X = features.apply_features(_train_fit(train), params)
    assert "listing_id" not in X.columns
    assert "sold_price" not in X.columns
    assert "needs_review" not in X.columns
    assert "is_anomaly" not in X.columns


def test_train_and_val_columns_aligned() -> None:
    train, val, _ = _splits()
    params = features.fit_features(_train_fit(train))
    X_train = features.apply_features(_train_fit(train), params)
    X_val = features.apply_features(val, params)
    assert list(X_train.columns) == list(X_val.columns)


def test_fit_only_uses_train(monkeypatch) -> None:
    train, val, _ = _splits()
    train_fit = _train_fit(train)
    seen: dict[str, list[pd.DataFrame]] = {"imputer": [], "encoder": [], "scale": []}
    originals = {
        "imputer": features.fit_imputer,
        "encoder": features.fit_encoder,
        "scale": features.fit_minmax,
    }

    def make_spy(name: str):
        def spy(df: pd.DataFrame):
            seen[name].append(df)
            return originals[name](df)

        return spy

    for attr, name in (
        ("fit_imputer", "imputer"),
        ("fit_encoder", "encoder"),
        ("fit_minmax", "scale"),
    ):
        monkeypatch.setattr(features, attr, make_spy(name))
    features.fit_features(train_fit)
    for name, frames in seen.items():
        assert len(frames) == 1, f"{name} 被调用了 {len(frames)} 次"
        assert len(frames[0]) == len(train_fit)
        assert set(frames[0].index) == set(train_fit.index)
    # 如果 fit_features 内部拼上 val，三个 spy 都会看到多余行，测试失败。


def test_unseen_category_is_flagged() -> None:
    train, val, _ = _splits()
    params = features.fit_features(_train_fit(train))
    changed_val = val.copy()
    changed_val.loc[changed_val.index[0], "switch_type"] = "外星轴"
    X_val = features.apply_features(changed_val, params)
    assert int(X_val["switch_type_unseen"].sum()) >= 1


def test_unknown_condition_raises() -> None:
    train, val, _ = _splits()
    params = features.fit_features(_train_fit(train))
    changed_val = val.copy()
    changed_val.loc[changed_val.index[0], "condition"] = "maybe"
    with pytest.raises(ValueError):
        features.apply_features(changed_val, params)


def test_unknown_has_box_raises() -> None:
    train, val, _ = _splits()
    params = features.fit_features(_train_fit(train))
    changed_val = val.copy()
    changed_val.loc[changed_val.index[0], "has_box"] = "maybe"
    with pytest.raises(ValueError):
        features.apply_features(changed_val, params)


def test_title_digit_count_not_constant() -> None:
    train, _, _ = _splits()
    params = features.fit_features(_train_fit(train))
    X = features.apply_features(_train_fit(train), params)
    assert X["title_digit_count"].nunique() > 1
