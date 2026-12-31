"""第 31 章图：3 组 6 个 SVG，light/dark。

运行：在 code/shiguang/foundation/ch31/ 下执行 python make_figures.py
输出：book/assets/images/ch31/fig-31-*.svg
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from data import load_data, make_toy_interaction
from features import FEATURE_NAMES, to_arrays
from forest import fit_forest_regressor
from importance import impurity_importance, permutation_scores
from matplotlib.patches import FancyArrowPatch, Rectangle
from trees import depth_curve

matplotlib.use("Agg", force=True)

BASE_DIR = Path(__file__).resolve().parents[4]
OUT_DIR = BASE_DIR / "book" / "assets" / "images" / "ch31"


def _style(dark: bool) -> dict[str, object]:
    return {
        "figure.facecolor": "#111111" if dark else "#ffffff",
        "axes.facecolor": "#111111" if dark else "#ffffff",
        "axes.edgecolor": "#dddddd" if dark else "#333333",
        "axes.labelcolor": "#dddddd" if dark else "#333333",
        "xtick.color": "#dddddd" if dark else "#333333",
        "ytick.color": "#dddddd" if dark else "#333333",
        "text.color": "#eeeeee" if dark else "#222222",
        "grid.color": "#444444" if dark else "#dddddd",
    }


def _save(fig, name: str, dark: bool) -> None:
    suffix = "dark" if dark else "light"
    path = OUT_DIR / f"{name}-{suffix}.svg"
    fig.savefig(path, format="svg", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"wrote {path}")


def _draw_tree(ax) -> None:
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    boxes = [
        (4.0, 4.8, "listed_price <= 327.50"),
        (2.0, 3.0, "listed_price <= 218.50"),
        (6.0, 3.0, "listed_price <= ..."),
        (1.0, 1.4, "leaf: low"),
        (3.2, 1.4, "leaf: mid-low"),
        (5.2, 1.4, "leaf: mid"),
        (7.2, 1.4, "leaf: high"),
    ]
    for x, y, label in boxes:
        width = 2.0 if y > 1.5 else 1.5
        ax.add_patch(
            Rectangle(
                (x - width / 2, y - 0.35),
                width,
                0.7,
                fill=False,
                linewidth=1.0,
            )
        )
        ax.text(x, y, label, ha="center", va="center", fontsize=8)
    edges = [((4.0, 4.45), (2.0, 3.35)), ((4.0, 4.45), (6.0, 3.35))]
    edges += [((2.0, 2.65), (1.0, 1.75)), ((2.0, 2.65), (3.2, 1.75))]
    edges += [((6.0, 2.65), (5.2, 1.75)), ((6.0, 2.65), (7.2, 1.75))]
    for start, end in edges:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8))
    ax.set_title("A depth-2 local tree (full depth=3 has 8 leaves)", fontsize=9)


def _plot_boundary(ax, dark: bool) -> None:
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier

    x, y = make_toy_interaction()
    tree = DecisionTreeClassifier(max_depth=2, random_state=31).fit(x, y)
    linear = LogisticRegression().fit(x, y)
    xx, yy = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(-1, 1, 200))
    grid = np.c_[xx.ravel(), yy.ravel()]
    z_tree = tree.predict(grid).reshape(xx.shape)
    z_linear = linear.predict(grid).reshape(xx.shape)
    colors = ["#7aa2f7", "#e0af68"] if dark else ["#4c78a8", "#f58518"]
    ax.contourf(xx, yy, z_tree, levels=[-0.5, 0.5, 1.5], colors=colors, alpha=0.18)
    ax.contour(xx, yy, z_linear, levels=[0.5], colors=["#bbbbbb"], linewidths=1.2)
    for label, marker in ((0, "o"), (1, "s")):
        mask = y == label
        ax.scatter(x[mask, 0], x[mask, 1], s=14, marker=marker, label=f"class {label}")
    ax.set_xlabel("x1")
    ax.set_ylabel("x2")
    ax.set_title("Tree boundary (shade) vs linear (line)", fontsize=9)
    ax.legend(fontsize=7, loc="upper right")


def figure_tree_boundary(dark: bool) -> None:
    with plt.rc_context(_style(dark)):
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
        _draw_tree(axes[0])
        _plot_boundary(axes[1], dark)
        fig.tight_layout()
        _save(fig, "fig-31-1-tree-boundary", dark)


def figure_depth_importance(dark: bool) -> None:
    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, y_val, _ = to_arrays(val)
    curve = depth_curve(x_train, y_train, x_val, y_val)
    forest = fit_forest_regressor(x_train, y_train)
    impurity = impurity_importance(forest, FEATURE_NAMES)
    permutation = permutation_scores(forest, x_val, y_val, FEATURE_NAMES)

    with plt.rc_context(_style(dark)):
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
        axes[0].plot(curve["max_depth"], curve["val_mae"], marker="o", color="#4c78a8")
        for depth, value in zip(curve["max_depth"], curve["val_mae"]):
            axes[0].annotate(
                f"{value:.2f}",
                (depth, value),
                textcoords="offset points",
                xytext=(0, 6),
                ha="center",
                fontsize=6,
            )
        axes[0].set_xlabel("max_depth")
        axes[0].set_ylabel("val MAE (CNY)")
        axes[0].set_title("Depth vs val MAE (not a clean U)", fontsize=9)
        top = impurity.head(6).iloc[::-1]
        axes[1].barh(top["feature"], top["impurity"], color="#4c78a8", alpha=0.8)
        axes[1].set_xlabel("normalized impurity importance")
        axes[1].set_title("Impurity importance (top 6)", fontsize=9)
        fig.tight_layout()
        _save(fig, "fig-31-2-depth-importance", dark)
    print("permutation top:")
    print(permutation.head(6).to_string(index=False))


def figure_shap(dark: bool) -> None:
    try:
        from shap_explain import (
            global_importance,
            make_explainer,
            require_shap,
            shap_frame,
            waterfall_table,
        )

        require_shap()
    except RuntimeError as exc:
        print(f"skip SHAP figure: {exc}")
        return

    _, train, val, _ = load_data()
    x_train, y_train, _ = to_arrays(train)
    x_val, _, _ = to_arrays(val)
    forest = fit_forest_regressor(x_train, y_train)
    explainer = make_explainer(forest)
    values = shap_frame(explainer, x_val, FEATURE_NAMES)
    global_frame = global_importance(values).head(6).iloc[::-1]
    local = waterfall_table(explainer, values, row=0)

    with plt.rc_context(_style(dark)):
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
        axes[0].barh(global_frame["feature"], global_frame["mean_abs_shap"], color="#4c78a8")
        axes[0].set_xlabel("mean |SHAP| (CNY)")
        axes[0].set_title("Global: mean |SHAP|", fontsize=9)
        colors = ["#4c78a8" if value >= 0 else "#e45756" for value in local["shap_value"]]
        axes[1].barh(local["feature"], local["shap_value"], color=colors)
        axes[1].axvline(0.0, color="#888888", linewidth=1.0)
        axes[1].set_xlabel("SHAP value (CNY)")
        axes[1].set_title("Local: one listing", fontsize=9)
        fig.tight_layout()
        _save(fig, "fig-31-3-shap", dark)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for dark in (False, True):
        figure_tree_boundary(dark)
        figure_depth_importance(dark)
        figure_shap(dark)


if __name__ == "__main__":
    main()
