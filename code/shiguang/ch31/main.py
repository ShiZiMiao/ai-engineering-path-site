"""第 31 章命令行入口：树、森林、GBDT、重要性、SHAP 与报告。"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from boosting import fit_hist_regressor, lightgbm_available
from cart import best_split, gini, grow_tree, predict_tree, variance
from compare import (
    best_regression_name,
    classification_rows,
    fit_classification_models,
    fit_regression_models,
    regression_rows,
)
from data import clip_stats, demo_table, load_data, make_toy_interaction
from features import FEATURE_NAMES, to_arrays
from forest import fit_forest_regressor
from importance import impurity_importance, merge_importance, permutation_scores
from metrics import classification_metrics, regression_metrics
from report import build_report, write_report
from trees import (
    depth_curve,
    fit_tree_classifier,
    fit_tree_regressor,
    leaf_curve,
    rules_text,
    tree_size,
)
from tuning import search_summary, tune_forest, tune_hist, tune_tree

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "exports/model_report.md"


def _split() -> tuple:
    """返回 df/train/val/test；所有命令共用同一口径。"""
    return load_data()


def _metrics_text(metrics: dict[str, float]) -> str:
    """把指标字典压成一行，避免每条命令重复 f-string。"""
    return " ".join(f"{key}={value:.3f}" for key, value in metrics.items())


def cmd_split() -> None:
    """打印数据事实、切分与 clip 统计。"""
    df, train, val, test = _split()
    positive = int(df["is_deep_discount"].sum())
    stats = clip_stats()
    print(f"rows: {len(df)}")
    print(f"unique_ids: {df['listing_id'].nunique()}")
    print(f"id_range: {df['listing_id'].min()} .. {df['listing_id'].max()}")
    print(f"date_range: {df['listed_at'].min()} .. {df['listed_at'].max()}")
    print(f"positive: {positive} ({positive / len(df):.1%})")
    print(f"train: {len(train)}  val: {len(val)}  test: {len(test)}")
    print(f"features: {len(FEATURE_NAMES)}")
    print(
        f"clip_hits: {stats['clip_hits']} "
        f"(floor {stats['at_floor']}, ceiling {stats['at_ceiling']})"
    )


def cmd_demo_split() -> None:
    """6 行构造小表：同一刀切出纯分类叶与低方差回归叶。"""
    table = demo_table()
    x = table["usage_months"].to_numpy(dtype=float).reshape(-1, 1)
    y_cls = table["is_deep_discount"].to_numpy(dtype=int)
    y_reg = table["sold_price"].to_numpy(dtype=float)
    print(table.to_string(index=False))
    print(f"gini_parent: {gini(y_cls):.3f}")
    cls_split = best_split(x, y_cls, criterion="gini")
    print(
        "gini_split: "
        f"threshold={cls_split['threshold']:.1f} "
        f"impurity={cls_split['impurity']:.3f} gain={cls_split['gain']:.3f}"
    )
    print(f"variance_parent: {variance(y_reg):.3f}")
    reg_split = best_split(x, y_reg, criterion="variance")
    print(
        "variance_split: "
        f"threshold={reg_split['threshold']:.1f} "
        f"impurity={reg_split['impurity']:.3f} gain={reg_split['gain']:.3f}"
    )


def cmd_tree() -> None:
    """回归树：规则 + 验证集指标；test 不出现。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_tree_regressor(x_train, y_train)
    print("size: " + " ".join(f"{key}={value}" for key, value in tree_size(model).items()))
    print(rules_text(model, FEATURE_NAMES))
    print("val: " + _metrics_text(regression_metrics(y_val, model.predict(x_val))))


def cmd_tree_cls() -> None:
    """分类树同构对照：叶节点投票，阈值固定 0.5。"""
    _, train, val, _ = _split()
    x_train, _, y_train = to_arrays(train)
    x_val, _, y_val = to_arrays(val)
    model = fit_tree_classifier(x_train, y_train)
    proba = model.predict_proba(x_val)[:, 1]
    print("size: " + " ".join(f"{key}={value}" for key, value in tree_size(model).items()))
    print("val: " + _metrics_text(classification_metrics(y_val, proba)))


def cmd_depth() -> None:
    """深度曲线：读 train/val，按 val 选复杂度；这份加性数据不保证先降后升。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    curve = depth_curve(x_train, y_train, x_val, y_val)
    print(curve[["max_depth", "train_mae", "val_mae"]].to_string(index=False))
    best = curve.loc[curve["val_mae"].idxmin()]
    print(f"best_depth: {int(best['max_depth'])}  val_mae: {best['val_mae']:.3f}")


def cmd_leaf() -> None:
    """固定深度，扫最小叶样本数；回答叶太大/太小。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    print(leaf_curve(x_train, y_train, x_val, y_val).to_string(index=False))


def cmd_forest() -> None:
    """随机森林：默认 300 棵、70% 特征；验证集指标。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_forest_regressor(x_train, y_train)
    print(f"n_estimators: {model.n_estimators}  max_features: {model.max_features}")
    print("val: " + _metrics_text(regression_metrics(y_val, model.predict(x_val))))


def cmd_boosting() -> None:
    """sklearn HistGradientBoosting：固定 max_iter，验证集指标。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_hist_regressor(x_train, y_train)
    print(f"max_iter: {model.max_iter}  learning_rate: {model.learning_rate}")
    print("val: " + _metrics_text(regression_metrics(y_val, model.predict(x_val))))
    print(f"lightgbm_available: {lightgbm_available()}")


def cmd_boosting_lgbm() -> None:
    """LightGBM 最小对照；L2 命令，未安装时只给安装提示。"""
    from boosting import fit_lgbm_regressor, lightgbm_available

    if not lightgbm_available():
        print("lightgbm: skipped (not installed)")
        print("install: python -m pip install -r requirements.txt")
        return
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_lgbm_regressor(x_train, y_train, x_val, y_val)
    print(f"best_iteration: {getattr(model, 'best_iteration_', 'n/a')}")
    print("val: " + _metrics_text(regression_metrics(y_val, model.predict(x_val))))


def cmd_importance() -> None:
    """不纯度 vs 置换重要性；置换在验证集上做。"""
    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_forest_regressor(x_train, y_train)
    impurity = impurity_importance(model, FEATURE_NAMES)
    permutation = permutation_scores(model, x_val, y_val, FEATURE_NAMES)
    merged = merge_importance(impurity, permutation)
    print(merged[["feature", "impurity", "permutation_mean"]].to_string(index=False))


def cmd_shap() -> None:
    """SHAP：全局 mean|SHAP| + 一条验证集挂牌的局部贡献。"""
    from shap_explain import (
        expected_value,
        global_importance,
        make_explainer,
        shap_frame,
        waterfall_table,
    )

    _, train, val, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    model = fit_forest_regressor(x_train, y_train)
    try:
        explainer = make_explainer(model)
    except RuntimeError as exc:
        print(f"shap: {exc}")
        return
    values = shap_frame(explainer, x_val, FEATURE_NAMES)
    print(f"base_value: {expected_value(explainer):.3f}")
    print("global:")
    print(global_importance(values).to_string(index=False))
    print("local (val row 0):")
    print(waterfall_table(explainer, values, row=0).to_string(index=False))
    prediction = float(model.predict(x_val[[0]])[0])
    print(f"prediction: {prediction:.3f}")
    print(f"actual: {float(y_val[0]):.3f}")


def cmd_compare() -> None:
    """验证集同表对照；test 不在这里出现。"""
    _, train, val, _ = _split()
    reg_models = fit_regression_models(train, val)
    cls_models = fit_classification_models(train, val)
    val_reg = regression_rows(val, reg_models)
    val_cls = classification_rows(val, cls_models)
    print("val regression:")
    print(val_reg.to_string(index=False))
    print(f"best_by_val_mae: {best_regression_name(val_reg)}")
    print("val classification:")
    print(val_cls.to_string(index=False))


def cmd_tune() -> None:
    """TimeSeriesSplit + Grid/Random Search；只看 train/val，不碰 test。"""
    _, train, _, _ = _split()
    x_train, y_train, _ = to_arrays(train)
    for name, search in (
        ("tree", tune_tree(x_train, y_train)),
        ("forest", tune_forest(x_train, y_train)),
        ("hist", tune_hist(x_train, y_train)),
    ):
        result = search_summary(search)
        params = ", ".join(f"{key}={value}" for key, value in result["best_params"].items())
        print(
            f"{name}: cv_mae={result['cv_mae_mean']:.3f} +/- {result['cv_mae_std']:.3f}  {params}"
        )


def cmd_report() -> None:
    """唯一写 test 的命令：验证集对照 + 一次 test + 解释。"""
    from shap_explain import global_importance, make_explainer, shap_frame

    df, train, val, test = _split()
    reg_models = fit_regression_models(train, val)
    cls_models = fit_classification_models(train, val)
    val_reg = regression_rows(val, reg_models)
    val_cls = classification_rows(val, cls_models)
    test_reg = regression_rows(test, reg_models)
    test_cls = classification_rows(test, cls_models)
    best_name = best_regression_name(val_reg)

    forest_model = reg_models.forest
    x_val, y_val, _ = to_arrays(val)
    importance = merge_importance(
        impurity_importance(forest_model, FEATURE_NAMES),
        permutation_scores(forest_model, x_val, y_val, FEATURE_NAMES),
    )
    shap_global = None
    try:
        explainer = make_explainer(forest_model)
        shap_global = global_importance(shap_frame(explainer, x_val, FEATURE_NAMES))
    except RuntimeError:
        shap_global = None

    positive = int(df["is_deep_discount"].sum())
    text = build_report(
        n_rows=len(df),
        positive_rate=positive / len(df),
        split_sizes={"train": len(train), "val": len(val), "test": len(test)},
        clip_hits=clip_stats(),
        val_reg=val_reg,
        val_cls=val_cls,
        test_reg=test_reg,
        test_cls=test_cls,
        best_name=best_name,
        importance=importance,
        shap_global=shap_global if shap_global is not None else pd.DataFrame(),
    )
    path = write_report(REPORT_PATH, text)
    print(f"report: {path}")
    print(f"best_by_val_mae: {best_name}")
    x_test, y_test, _ = to_arrays(test)
    test_linear = regression_metrics(y_test, reg_models.linear.predict(x_test))
    print("test linear: " + " ".join(f"{key}={value:.3f}" for key, value in test_linear.items()))


def cmd_check() -> None:
    """固定口径与不变量；通过只说明这些检查没发现问题。"""
    df, train, val, test = _split()
    assert len(df) == 360
    assert int(df["is_deep_discount"].sum()) == 100
    assert (len(train), len(val), len(test)) == (216, 72, 72)
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    assert x_train.shape == (216, len(FEATURE_NAMES))
    assert x_val.shape == (72, len(FEATURE_NAMES))

    tree = fit_tree_regressor(x_train, y_train, max_depth=3)
    assert tree.get_depth() <= 3
    assert np.isfinite(tree.predict(x_val)).all()

    forest_a = fit_forest_regressor(x_train, y_train, n_estimators=30)
    forest_b = fit_forest_regressor(x_train, y_train, n_estimators=30)
    assert np.allclose(forest_a.predict(x_val), forest_b.predict(x_val))

    hist = fit_hist_regressor(x_train, y_train, max_iter=30)
    assert np.isfinite(hist.predict(x_val)).all()

    try:
        from shap_explain import additivity_error, make_explainer, shap_frame

        explainer = make_explainer(forest_a)
        values = shap_frame(explainer, x_val, FEATURE_NAMES)
        assert additivity_error(forest_a, explainer, x_val, values) < 1e-4
    except RuntimeError:
        print("shap: skipped (not installed)")
    print("check: ok")


def cmd_cart() -> None:
    """L3：从零 CART 与 sklearn 深度 2 树对照；只看构造小表/训练集。"""
    table = demo_table()
    x = table["usage_months"].to_numpy(dtype=float).reshape(-1, 1)
    y = table["sold_price"].to_numpy(dtype=float)
    tree = grow_tree(x, y, max_depth=2, criterion="variance")
    pred = predict_tree(tree, x)
    from sklearn.tree import DecisionTreeRegressor

    sk = DecisionTreeRegressor(max_depth=2, random_state=31).fit(x, y)
    print(f"cart_predictions: {np.round(pred, 3).tolist()}")
    print(f"sklearn_predictions: {np.round(sk.predict(x), 3).tolist()}")


def cmd_toy() -> None:
    """二维 XOR 示意数据：只进图，不进指标/数据卡。"""
    x, y = make_toy_interaction()
    print(f"toy_shape: {x.shape}")
    print(f"toy_positive: {int(y.sum())} ({y.mean():.1%})")


COMMANDS = {
    "split": cmd_split,
    "demo_split": cmd_demo_split,
    "tree": cmd_tree,
    "tree_cls": cmd_tree_cls,
    "depth": cmd_depth,
    "leaf": cmd_leaf,
    "forest": cmd_forest,
    "boosting": cmd_boosting,
    "boosting_lgbm": cmd_boosting_lgbm,
    "importance": cmd_importance,
    "shap": cmd_shap,
    "tune": cmd_tune,
    "compare": cmd_compare,
    "report": cmd_report,
    "check": cmd_check,
    "cart": cmd_cart,
    "toy": cmd_toy,
}


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "split"
    if command not in COMMANDS:
        print("usage: python main.py " + " | ".join(COMMANDS))
        raise SystemExit(2)
    COMMANDS[command]()


if __name__ == "__main__":
    main()
