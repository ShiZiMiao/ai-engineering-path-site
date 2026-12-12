"""第 28 章管线：切分、特征拟合/变换与泄漏诊断。"""

from __future__ import annotations

import numpy as np
import pandas as pd
from features import apply_features, fit_features
from quality import clean_for_modeling, time_split


def random_split(
    df: pd.DataFrame,
    seed: int = 42,
    train_frac: float = 0.6,
    val_frac: float = 0.2,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """随机切分，只作对照；定价主线用时间切分。"""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(df))
    n_train = int(round(len(df) * train_frac))
    n_val = int(round(len(df) * val_frac))
    train = df.iloc[order[:n_train]].copy()
    val = df.iloc[order[n_train : n_train + n_val]].copy()
    test = df.iloc[order[n_train + n_val :]].copy()
    return train, val, test


def add_intercept(X: pd.DataFrame) -> np.ndarray:
    return np.column_stack([np.ones(len(X)), X.to_numpy(dtype=float)])


def fit_lstsq(X: pd.DataFrame, y: pd.Series) -> np.ndarray:
    weights, *_ = np.linalg.lstsq(add_intercept(X), y.to_numpy(dtype=float), rcond=None)
    return weights


def predict(X: pd.DataFrame, weights: np.ndarray) -> np.ndarray:
    return add_intercept(X) @ weights


def mse(y_true: pd.Series, y_pred: np.ndarray) -> float:
    return float(np.mean((y_true.to_numpy(dtype=float) - y_pred) ** 2))


def prepare_xy(df: pd.DataFrame, params: dict[str, object]) -> tuple[pd.DataFrame, pd.Series]:
    X = apply_features(df, params)
    y = df["sold_price"].astype(float)
    return X, y


def _without_anomaly(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[~df["is_anomaly"]].copy()


def evaluate_split(train: pd.DataFrame, val: pd.DataFrame) -> dict[str, float | int]:
    """训练集去异常后 fit；val 去异常后评估，异常行只计数。"""
    train_fit = _without_anomaly(train)
    val_eval = _without_anomaly(val)
    params = fit_features(train_fit)
    X_train, y_train = prepare_xy(train_fit, params)
    X_val, y_val = prepare_xy(val_eval, params)
    weights = fit_lstsq(X_train, y_train)
    return {
        "n_features": int(X_train.shape[1]),
        "n_train_fit": int(len(train_fit)),
        "excluded_anomaly_train": int(train["is_anomaly"].sum()),
        "n_val_eval": int(len(val_eval)),
        "excluded_anomaly_val": int(val["is_anomaly"].sum()),
        "train_mse": mse(y_train, predict(X_train, weights)),
        "val_mse": mse(y_val, predict(X_val, weights)),
    }


def _usage_frame(df: pd.DataFrame, median: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "usage_months": df["usage_months"].fillna(median).astype(float),
            "usage_months_missing": df["usage_months"].isna().astype(float),
        },
        index=df.index,
    )


def leak_demo(df: pd.DataFrame) -> dict[str, float | int]:
    """目标泄漏、插补泄漏、随机 vs 时间切分。"""
    train, val, _ = time_split(df)
    train_fit = _without_anomaly(train)
    val_eval = _without_anomaly(val)
    clean = evaluate_split(train, val)

    params = fit_features(train_fit)
    X_train, y_train = prepare_xy(train_fit, params)
    X_val, y_val = prepare_xy(val_eval, params)
    X_train["final_price"] = train_fit["sold_price"].to_numpy(dtype=float) * 0.98 + 1.0
    X_val["final_price"] = val_eval["sold_price"].to_numpy(dtype=float) * 0.98 + 1.0
    weights = fit_lstsq(X_train, y_train)
    target_leak_val = mse(y_val, predict(X_val, weights))

    train_median = float(train_fit["usage_months"].median())
    train_val_median = float(pd.concat([train_fit, val_eval])["usage_months"].median())
    X_train_clean = _usage_frame(train_fit, train_median)
    weights_clean = fit_lstsq(X_train_clean, train_fit["sold_price"])
    val_mse_train_params = mse(
        val_eval["sold_price"],
        predict(_usage_frame(val_eval, train_median), weights_clean),
    )
    X_train_leaky = _usage_frame(train_fit, train_val_median)
    weights_leaky = fit_lstsq(X_train_leaky, train_fit["sold_price"])
    val_mse_full_params = mse(
        val_eval["sold_price"],
        predict(_usage_frame(val_eval, train_val_median), weights_leaky),
    )

    r_train, r_val, _ = random_split(df, seed=42)
    random_result = evaluate_split(r_train, r_val)

    return {
        "clean_train_mse": clean["train_mse"],
        "clean_val_mse": clean["val_mse"],
        "target_leak_val_mse": target_leak_val,
        "preprocessing_train_median": train_median,
        "preprocessing_train_val_median": train_val_median,
        "preprocessing_val_mse_train_params": val_mse_train_params,
        "preprocessing_val_mse_full_params": val_mse_full_params,
        "random_split_val_mse": float(random_result["val_mse"]),
        "time_split_val_mse": clean["val_mse"],
        "n_features": clean["n_features"],
        "excluded_anomaly_train": clean["excluded_anomaly_train"],
        "excluded_anomaly_val": clean["excluded_anomaly_val"],
    }


if __name__ == "__main__":
    from data import make_listings

    raw = make_listings()
    cleaned, _ = clean_for_modeling(raw)
    for key, value in leak_demo(cleaned).items():
        print(f"{key}: {value}")
