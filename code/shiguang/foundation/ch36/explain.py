"""可解释性复盘：全局置换重要性 + 分组 + 单条对照。

主路径只依赖 scikit-learn；SHAP 留在第 31 章的 L3 文字路径，本章不给
未验证的 SHAP 读数。可解释性回答“模型学到了什么”，不回答“市场因果”。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from artifacts import PriceBundle
from baseline import prepare
from features import T1_FEATURES, build_matrix
from models import predict_price
from p1config import SEED
from predict import listing_frame, predict_t1


def feature_group(name: str) -> str:
    if name.startswith("model_") and not name.endswith("_missing"):
        return "型号"
    if name.startswith("category_") and not name.endswith("_missing"):
        return "品类"
    if name in {"condition_ord"}:
        return "成色"
    if name in {"usage_months"}:
        return "使用月数"
    if name in {"has_box"}:
        return "配件"
    if name.endswith("_missing"):
        return "缺失"
    return "其他"


def group_importance(
    feature_names: tuple[str, ...],
    importances: np.ndarray,
) -> list[dict[str, float | str]]:
    """把 one-hot 的逐列重要性加回业务组；组内相加拿的是量级，不是因果。"""
    values = np.asarray(importances, dtype=float)
    if len(values) != len(feature_names):
        raise ValueError("特征名与重要性长度不一致")
    totals: dict[str, float] = {}
    for name, value in zip(feature_names, values, strict=True):
        group = feature_group(name)
        totals[group] = totals.get(group, 0.0) + float(max(value, 0.0))
    rows = [{"group": group, "importance": value} for group, value in totals.items()]
    rows.sort(key=lambda row: float(row["importance"]), reverse=True)
    return rows


def compute_importance(bundle: PriceBundle, val_sold: pd.DataFrame) -> dict[str, object]:
    x_val = build_matrix(val_sold, "t1", bundle.stats).to_numpy(dtype=float)
    y_val = pd.to_numeric(val_sold["sold_price"], errors="coerce").to_numpy(dtype=float)
    result = permutation_importance(
        bundle.model,
        x_val,
        y_val,
        n_repeats=5,
        random_state=SEED,
        scoring="neg_mean_absolute_error",
        n_jobs=1,
    )
    groups = group_importance(T1_FEATURES, result.importances_mean)
    features = [
        {"feature": name, "importance": float(max(value, 0.0))}
        for name, value in zip(T1_FEATURES, result.importances_mean, strict=True)
    ]
    features.sort(key=lambda row: float(row["importance"]), reverse=True)
    return {
        "method": "permutation_importance",
        "n_repeats": 5,
        "seed": SEED,
        "n_val": int(len(val_sold)),
        "groups": groups,
        "features": features[:10],
    }


def local_compare(
    bundle: PriceBundle,
    listing: dict[str, object],
    val_sold: pd.DataFrame | None = None,
) -> dict[str, object]:
    """一条挂牌：模型 vs 基线 + 分组遮挡贡献（近似，不是 SHAP）。"""
    result = predict_t1(bundle, listing)
    frame = listing_frame(listing)
    baseline = float(bundle.baseline.predict(prepare(frame))[0])
    contributions: list[dict[str, float | str]] = []
    if val_sold is not None and len(val_sold):
        x_val = build_matrix(val_sold, "t1", bundle.stats).to_numpy(dtype=float)
        x_one = build_matrix(frame, "t1", bundle.stats).to_numpy(dtype=float)
        medians = np.median(x_val, axis=0)
        raw_pred = float(predict_price(bundle.model, x_one)[0])
        for group in ("品类", "型号", "成色", "使用月数", "配件", "缺失"):
            indices = [i for i, name in enumerate(T1_FEATURES) if feature_group(name) == group]
            if not indices:
                continue
            occluded = x_one.copy()
            occluded[0, indices] = medians[indices]
            without = float(predict_price(bundle.model, occluded)[0])
            contributions.append({"group": group, "delta": round(raw_pred - without, 1)})
    return {
        "listing_id": listing.get("listing_id", "example"),
        "model_price": result["reference_price"],
        "baseline_price": round(baseline, 1),
        "delta": round(float(result["reference_price"]) - baseline, 1),
        "fallback": result["fallback"],
        "group_contributions": contributions,
    }


def render_explain(importance: dict[str, object], local: dict[str, object]) -> str:
    groups = importance["groups"]
    features = importance["features"]
    lines = [
        "# P1 可解释性复盘（T1 参考价）",
        "",
        "> 方法：scikit-learn `permutation_importance`，val 已成交行，"
        f"`n_repeats={importance['n_repeats']}`，`seed={importance['seed']}`。",
        "> 它回答“模型依赖哪些特征”，不回答“市场为什么这样定价”。",
        "",
        "## 1. 全局：分组重要性",
        "",
        "| 组 | 重要性（MAE 增加，元） | 读法 |",
        "|---|---:|---|",
    ]
    readings = {
        "品类": "模型用品类分基准价；本轮贡献最大",
        "型号": "次主信号；缺失时参考价置信度低",
        "使用月数": "有贡献但量级较小；不适合单独定价",
        "成色": "成色越好，参考价越高；方向符合业务直觉",
        "配件": "箱说齐全有正向贡献；量级小",
        "缺失": "缺失指示帮助模型分流；不是价格信号",
        "其他": "检查是否还有未归组的列",
    }
    for row in groups:
        lines.append(
            f"| {row['group']} | {float(row['importance']):.3f} | "
            f"{readings.get(str(row['group']), '—')} |"
        )
    lines.extend(
        [
            "",
            "## 2. 逐列 top 10",
            "",
            "| 特征 | 重要性（MAE 增加，元） |",
            "|---|---:|",
        ]
    )
    for row in features:
        lines.append(f"| `{row['feature']}` | {float(row['importance']):.3f} |")
    lines.extend(
        [
            "",
            "## 3. 单条对照（构造示例）",
            "",
            f"- `listing_id`：{local['listing_id']}",
            f"- 模型参考价：{local['model_price']} 元",
            f"- 基线参考价：{local['baseline_price']} 元",
            f"- 差值：{local['delta']} 元；回退：{local['fallback']}",
            "",
            "分组遮挡贡献（把该组替换成 val 中位数后，参考价的变化；近似，不是 SHAP）：",
            "",
            "| 组 | 参考价变化（元） |",
            "|---|---:|",
        ]
    )
    contributions = local.get("group_contributions", [])
    if contributions:
        for row in contributions:
            lines.append(f"| {row['group']} | {float(row['delta']):+.1f} |")
    else:
        lines.append("| 未生成 | — |")
    lines.extend(
        [
            "",
            "单条差值只说明“这条挂牌上模型与基线不同”，不说明哪个更接近市场；"
            "遮挡贡献只说明“模型内部哪组把价格推高/推低”，不是因果。",
            "",
            "## 4. 能说明 / 不能说明",
            "",
            "- 能说明：模型主要依赖品类、型号等特征；缺失指示的贡献可以单独检查。",
            "- 能说明：某条挂牌的预测可以被拆到特征组，便于运营问“为什么”。",
            "- 不能说明：特征重要性不是因果效应；不能说“使用月数每多 1 个月降价 X 元”。",
            "- 不能说明：T2 的 `risk_label` 是代理标签，解释只说明模型学了什么，不说明什么是欺诈。",
            "- 不能说明：没有受保护属性审计，不能下公平性结论。",
            "",
        ]
    )
    return "\n".join(lines)


def write_explain(
    importance: dict[str, object],
    local: dict[str, object],
    path: Path,
) -> Path:
    path.write_text(render_explain(importance, local), encoding="utf-8")
    return path


def make_figure(groups: list[dict[str, float | str]], out_dir: Path, dark: bool = False) -> Path:
    """图 36.2：分组重要性横向柱状图；浅/深各一张。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    labels = [str(row["group"]) for row in groups][::-1]
    values = [float(row["importance"]) for row in groups][::-1]
    background = "#0f1115" if dark else "#ffffff"
    text = "#f5f5f5" if dark else "#1f2328"
    bar = "#7aa2f7" if dark else "#2f6feb"
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=160)
    fig.patch.set_facecolor(background)
    ax.set_facecolor(background)
    ax.barh(labels, values, color=bar, height=0.62)
    ax.set_xlabel("MAE 增加（元）", color=text, fontsize=10)
    ax.set_title("T1 分组重要性（permutation，val）", color=text, fontsize=11)
    ax.tick_params(colors=text, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color(text)
    ax.grid(axis="x", color=text, alpha=0.15, linewidth=0.6)
    ax.set_axisbelow(True)
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "dark" if dark else "light"
    path = out_dir / f"fig-36-2-importance-{suffix}.svg"
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=background)
    plt.close(fig)
    return path
