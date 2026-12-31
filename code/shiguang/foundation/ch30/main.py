"""第 30 章命令行入口：数据、从零实现、sklearn 对照、调优与报告。"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from baseline import price_baseline, rule_score, threshold_by_f1
from data import demo_linear, demo_logistic, load_data
from features import RAW_FEATURES, add_constant, to_arrays
from linear import closed_form, mse, mse_gradient, predict_linear, train_linear
from logistic import (
    cross_entropy,
    logistic_gradient,
    predict_proba,
    sigmoid,
    train_logistic,
)
from report import build_report, write_report

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "exports/model_report.md"


def _val_test() -> tuple:
    """返回 train/val/test 三张表。"""
    _, train, val, test = load_data()
    return train, val, test


def cmd_split() -> None:
    """打印数据事实与切分大小；这些是本章所有报告的固定口径。"""
    df, train, val, test = load_data()
    pos = int(df["is_deep_discount"].sum())
    print(f"rows: {len(df)}")
    print(f"unique_ids: {df['listing_id'].nunique()}")
    print(f"id_range: {df['listing_id'].min()} .. {df['listing_id'].max()}")
    print(f"date_range: {df['listed_at'].min()} .. {df['listed_at'].max()}")
    print(f"positive: {pos} ({pos / len(df):.1%})")
    print(f"train: {len(train)}  val: {len(val)}  test: {len(test)}")
    print(f"features: {len(RAW_FEATURES)} (+ constant = {len(RAW_FEATURES) + 1})")


def cmd_demo() -> None:
    """3 行小表的手算对照；输出是精确值，可直接写进正文。"""
    linear = demo_linear()
    x = linear["x"].to_numpy(dtype=float)
    y = linear["y"].to_numpy(dtype=float)
    pred = linear["pred"].to_numpy(dtype=float)
    xb = add_constant(x.reshape(-1, 1))
    weights = np.array([1.0, 2.0])  # b=1, w=2
    grad = mse_gradient(xb, y, weights)
    print(f"linear_mse: {mse(y, pred):.3f}")
    print(f"linear_grad_b: {grad[0]:.3f}")
    print(f"linear_grad_w: {grad[1]:.3f}")

    table = demo_logistic()
    z = table["z"].to_numpy(dtype=float)
    y_cls = table["y"].to_numpy(dtype=float)
    p = sigmoid(z)
    xb = add_constant(z.reshape(-1, 1))
    weights = np.array([0.0, 1.0])  # b=0, w=1
    grad = logistic_gradient(xb, y_cls, weights)
    print("logistic_p: " + " ".join(f"{value:.3f}" for value in p))
    print(f"logistic_ce: {cross_entropy(y_cls, p):.3f}")
    print(f"logistic_grad_b: {grad[0]:.3f}")
    print(f"logistic_grad_w: {grad[1]:.3f}")


def _linear_results() -> dict[str, object]:
    """训练线性回归并在验证集上对照规则基线。"""
    from sklearn_compare import fit_linear_sklearn, regression_metrics

    train, val, _ = _val_test()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)

    model = train_linear(x_train, y_train)
    pred_ours = predict_linear(model, x_val)
    sk = fit_linear_sklearn(x_train, y_train)
    pred_sk = sk.predict(x_val)
    baseline = 0.85 * val["listed_price"].to_numpy(dtype=float)

    return {
        "model": model,
        "sklearn": sk,
        "pred_val": pred_ours,
        "sklearn_pred_val": pred_sk,
        "ours": regression_metrics(y_val, pred_ours),
        "sklearn_metrics": regression_metrics(y_val, pred_sk),
        "baseline": regression_metrics(y_val, baseline),
        "train_loss": model.losses[-1] if model.losses else float("nan"),
        "iterations": model.iterations,
    }


def _baseline_results() -> dict[str, object]:
    """回归与分类规则基线；分类基线在验证集按 F1 选阈值。"""
    from sklearn_compare import regression_metrics

    _, val, _ = _val_test()
    y_reg = val["sold_price"].to_numpy(dtype=float)
    y_cls = val["is_deep_discount"].to_numpy(dtype=int)
    threshold, cls_metrics = threshold_by_f1(y_cls, rule_score(val))
    return {
        "regression": regression_metrics(y_reg, price_baseline(val)),
        "classification": cls_metrics,
        "threshold": threshold,
    }


def _logistic_results() -> dict[str, object]:
    """训练逻辑回归并在验证集上对照 sklearn。"""
    from sklearn_compare import classification_metrics, fit_logistic_sklearn

    train, val, _ = _val_test()
    x_train, _, y_train = to_arrays(train)
    x_val, _, y_val = to_arrays(val)

    model = train_logistic(x_train, y_train)
    proba = predict_proba(model, x_val)
    sk = fit_logistic_sklearn(x_train, y_train, c_value=1e6)
    proba_sk = sk.predict_proba(x_val)[:, 1]

    return {
        "model": model,
        "sklearn": sk,
        "proba": proba,
        "sklearn_proba": proba_sk,
        "ours": classification_metrics(y_val, proba),
        "sklearn_metrics": classification_metrics(y_val, proba_sk),
        "train_loss": model.losses[-1] if model.losses else float("nan"),
        "iterations": model.iterations,
    }


def _tuning_results() -> dict[str, object]:
    """在训练集上做 Grid/Random 搜索，验证集只用于最后比较。"""
    from sklearn_compare import classification_metrics
    from tuning import (
        grid_search_logistic,
        random_search_logistic,
        search_summary,
    )

    train, val, _ = _val_test()
    x_train, _, y_train = to_arrays(train)
    x_val, _, y_val = to_arrays(val)

    grid = grid_search_logistic(x_train, y_train)
    rand = random_search_logistic(x_train, y_train)
    grid_sum = search_summary(grid)
    rand_sum = search_summary(rand)
    best = grid_sum if float(grid_sum["cv_mean"]) >= float(rand_sum["cv_mean"]) else rand_sum
    proba = best["best_estimator"].predict_proba(x_val)[:, 1]
    threshold, val_at_threshold = threshold_by_f1(y_val, proba)
    return {
        "grid": grid_sum,
        "random": rand_sum,
        "best": best,
        "val": classification_metrics(y_val, proba),
        "threshold": threshold,
        "val_at_threshold": val_at_threshold,
    }


def cmd_linear() -> None:
    """从零线性回归 vs sklearn；验证集读数。"""
    result = _linear_results()
    print(f"iterations: {result['iterations']}")
    print("model                 MAE      RMSE        R2")
    for name, metrics in (
        ("from-scratch", result["ours"]),
        ("sklearn", result["sklearn_metrics"]),
        ("baseline 0.85*price", result["baseline"]),
    ):
        print(f"{name:20s} {metrics['mae']:7.3f} {metrics['rmse']:9.3f} {metrics['r2']:9.3f}")


def cmd_logistic() -> None:
    """从零逻辑回归 vs sklearn；验证集读数。"""
    result = _logistic_results()
    print(f"iterations: {result['iterations']}")
    print("model                 Acc      P      R     F1    AUC")
    for name, metrics in (
        ("from-scratch", result["ours"]),
        ("sklearn C=1e6", result["sklearn_metrics"]),
    ):
        print(
            f"{name:20s} {metrics['accuracy']:6.3f} {metrics['precision']:6.3f}"
            f" {metrics['recall']:6.3f} {metrics['f1']:6.3f} {metrics['roc_auc']:6.3f}"
        )


def cmd_linear_fail() -> None:
    """复现未标准化 + 大学习率的失败版本；只用于诊断。"""
    train, _, _ = _val_test()
    x_train, y_train, _ = to_arrays(train)
    model = train_linear(x_train, y_train, lr=0.5, standardize=False)
    print(f"iterations: {model.iterations}")
    print(f"first_loss: {model.losses[0]:.6f}")
    print(f"last_loss: {model.losses[-1]:.6f}")
    print(f"finite: {bool(np.isfinite(model.losses[-1]))}")


def cmd_sklearn() -> None:
    """打印 sklearn 系数：线性回归用原始单位，逻辑回归用标准化尺度。"""
    from sklearn_compare import (
        fit_linear_sklearn,
        fit_logistic_sklearn,
        linear_coefficients,
        logistic_coefficients,
    )

    train, _, _ = _val_test()
    x_train, y_train, y_cls = to_arrays(train)
    linear = fit_linear_sklearn(x_train, y_train)
    logistic = fit_logistic_sklearn(x_train, y_cls, c_value=1e6)

    print(f"linear_intercept: {linear.intercept_:.3f}")
    print("linear_coefficients (元/单位):")
    for name, coef in linear_coefficients(linear, RAW_FEATURES):
        print(f"  {name:24s} {coef:8.3f}")
    print("logistic_coefficients (标准化尺度，只看符号/相对大小):")
    for name, coef in logistic_coefficients(logistic, RAW_FEATURES):
        print(f"  {name:24s} {coef:8.3f}")


def cmd_tune() -> None:
    """Grid vs Random；报告最佳参数、CV 均值/标准差、验证集指标。"""
    result = _tuning_results()
    for name, summary in (("grid", result["grid"]), ("random", result["random"])):
        params = ", ".join(f"{key}={value}" for key, value in summary["best_params"].items())
        print(f"{name}: cv_auc={summary['cv_mean']:.3f} +/- {summary['cv_std']:.3f}  {params}")
    best = result["best"]
    print(f"best_params: {best['best_params']}")
    print(f"best_threshold: {result['threshold']:.3f}")
    print("best_val@0.5: " + " ".join(f"{key}={value:.3f}" for key, value in result["val"].items()))
    print(
        "best_val@threshold: "
        + " ".join(f"{key}={value:.3f}" for key, value in result["val_at_threshold"].items())
    )


def cmd_report() -> None:
    """写最终报告；测试集只在最终模型上出现一次。"""
    from sklearn_compare import classification_metrics

    linear = _linear_results()
    baseline = _baseline_results()
    logistic = _logistic_results()
    tuning = _tuning_results()

    train, val, test = _val_test()
    x_test, _, y_cls_test = to_arrays(test)
    test_proba = tuning["best"]["best_estimator"].predict_proba(x_test)[:, 1]
    test_metrics = classification_metrics(
        y_cls_test,
        test_proba,
        threshold=float(tuning["threshold"]),
    )
    positive_count = int(
        train["is_deep_discount"].sum()
        + val["is_deep_discount"].sum()
        + test["is_deep_discount"].sum()
    )
    n_total = len(train) + len(val) + len(test)

    text = build_report(
        n_rows=n_total,
        positive_rate=positive_count / n_total,
        split_sizes={"train": len(train), "val": len(val), "test": len(test)},
        feature_names=RAW_FEATURES,
        baseline_metrics=baseline["regression"],
        baseline_cls=baseline["classification"],
        baseline_threshold=baseline["threshold"],
        linear_metrics=linear["ours"],
        logistic_ours=logistic["ours"],
        logistic_metrics=tuning["val_at_threshold"],
        logistic_threshold=tuning["threshold"],
        tuning=tuning["best"],
    )
    text += "\n## 6. 测试集（最终模型，只报一次）\n\n"
    text += "| 模型 | Accuracy | Precision | Recall | F1 | ROC-AUC |\n"
    text += "|---|---:|---:|---:|---:|---:|\n"
    text += (
        f"| 逻辑回归（阈值 {float(tuning['threshold']):.3f}） | {test_metrics['accuracy']:.3f} | "
        f"{test_metrics['precision']:.3f} | {test_metrics['recall']:.3f} | "
        f"{test_metrics['f1']:.3f} | {test_metrics['roc_auc']:.3f} |\n"
    )
    path = write_report(REPORT_PATH, text)
    print(f"report: {path}")
    print(f"test_auc: {test_metrics['roc_auc']:.3f}")


def _gradient_check() -> None:
    """用中心差分核对两个梯度；check 命令的一部分。"""
    rng = np.random.default_rng(0)
    x = rng.normal(size=(20, 3))
    y = rng.normal(size=20)
    xb = add_constant(x)
    w = rng.normal(size=xb.shape[1])
    analytic = mse_gradient(xb, y, w)
    numeric = np.zeros_like(w)
    eps = 1e-6
    for i in range(len(w)):
        wp = w.copy()
        wm = w.copy()
        wp[i] += eps
        wm[i] -= eps
        numeric[i] = (mse(y, xb @ wp) - mse(y, xb @ wm)) / (2 * eps)
    if not np.allclose(analytic, numeric, rtol=1e-5, atol=1e-6):
        raise AssertionError("linear gradient check failed")

    y_cls = (rng.random(20) < 0.3).astype(float)
    analytic = logistic_gradient(xb, y_cls, w)
    for i in range(len(w)):
        wp = w.copy()
        wm = w.copy()
        wp[i] += eps
        wm[i] -= eps
        p_plus = sigmoid(xb @ wp)
        p_minus = sigmoid(xb @ wm)
        numeric[i] = (cross_entropy(y_cls, p_plus) - cross_entropy(y_cls, p_minus)) / (2 * eps)
    if not np.allclose(analytic, numeric, rtol=1e-4, atol=1e-5):
        raise AssertionError("logistic gradient check failed")


def cmd_check() -> None:
    """固定口径与数值不变量；通过只说明这些检查没发现问题。"""
    df, train, val, test = load_data()
    assert len(df) == 360
    assert int(df["is_deep_discount"].sum()) == 100
    assert (len(train), len(val), len(test)) == (216, 72, 72)
    x, _, _ = to_arrays(df)
    assert x.shape == (360, len(RAW_FEATURES))
    assert add_constant(x).shape == (360, len(RAW_FEATURES) + 1)
    _gradient_check()

    train_x, train_y, train_cls = to_arrays(train)
    linear = train_linear(train_x, train_y)
    logistic = train_logistic(train_x, train_cls)
    assert np.isfinite(linear.weights).all()
    assert np.isfinite(logistic.weights).all()
    assert linear.losses[-1] <= linear.losses[0]
    assert logistic.losses[-1] <= logistic.losses[0]
    proba = predict_proba(logistic, train_x)
    assert np.all((proba >= 0.0) & (proba <= 1.0))
    print("check: ok")


def cmd_closed_form() -> None:
    """L3：闭式解与梯度下降的预测对照；不进入统一验收。"""
    train, val, _ = _val_test()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = train_linear(x_train, y_train)
    weights = closed_form(x_train, y_train)
    pred_cf = add_constant(x_val) @ weights
    pred_gd = predict_linear(model, x_val)
    print(f"max_abs_diff: {np.max(np.abs(pred_cf - pred_gd)):.3f}")
    print(f"closed_form_mae: {np.mean(np.abs(y_val - pred_cf)):.3f}")


COMMANDS = {
    "split": cmd_split,
    "demo": cmd_demo,
    "linear": cmd_linear,
    "linear_fail": cmd_linear_fail,
    "logistic": cmd_logistic,
    "sklearn": cmd_sklearn,
    "tune": cmd_tune,
    "report": cmd_report,
    "check": cmd_check,
    "closed_form": cmd_closed_form,
}


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "split"
    if command not in COMMANDS:
        print("usage: python main.py " + " | ".join(COMMANDS))
        raise SystemExit(2)
    COMMANDS[command]()


if __name__ == "__main__":
    main()
