"""评估报告：把指标、曲线与边界写成一份可复现的 Markdown。"""

from __future__ import annotations

from pathlib import Path


def _fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def _table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def build_report(
    *,
    n_rows: int,
    positive_rate: float,
    split_sizes: dict[str, int],
    seed: int,
    time_window: str,
    positive_label: str,
    roc_auc: float,
    average_precision: float,
    regression_rows: list[tuple[str, float, float, float, float, float]],
    classification_rows: list[tuple[str, float, float, float, float, float]],
    cv_rows: list[tuple[str, float, float]],
    threshold: float,
    cost: float,
    confusion: dict[str, int],
    test_rows: list[tuple[str, float, float, float, float, float]],
) -> str:
    """生成报告正文；所有数字由调用方传入，避免报告函数自己重算。"""
    parts: list[str] = [
        "# 第 29 章模型评估报告",
        "",
        "> 合成教学数据，不是拾光集市真实成交，也不代表平台规模；不用于 P1 真实定价。",
        "> 测试集只在本报告报一次；阈值在验证集上选择。",
        "",
        "## 1. 数据与切分",
        "",
        "- 来源：`code/shiguang/foundation/ch29/data.py`（运行时生成，不落盘）。",
        f"- seed：{seed}；时间窗：{time_window}。",
        f"- 正例定义：`{positive_label}`；正例比例：{_fmt(positive_rate * 100, 1)}%。",
        f"- 样本量：{n_rows} 行。",
        "- 切分：按 `listed_at` 排序后 60/20/20；CV 只在训练集上做。",
        f"- 行数：train={split_sizes['train']}，val={split_sizes['val']}，"
        f"test={split_sizes['test']}。",
        "",
        "## 2. 回归指标（验证集）",
        "",
        _table(
            ["基线", "MAE", "MSE", "RMSE", "R²", "MAPE (%)"],
            [
                [name, _fmt(a), _fmt(b), _fmt(c), _fmt(d), _fmt(e)]
                for name, a, b, c, d, e in regression_rows
            ],
        ),
        "",
        "## 3. 分类指标（验证集；test 只报一次）",
        "",
        _table(
            ["口径", "阈值", "Accuracy", "Precision", "Recall", "F1"],
            [
                [name, _fmt(t), _fmt(a), _fmt(p), _fmt(r), _fmt(f)]
                for name, t, a, p, r, f in classification_rows
            ],
        ),
        "",
        "## 4. 排序指标（验证集）",
        "",
        _table(
            ["指标", "值"],
            [["ROC-AUC", _fmt(roc_auc)], ["Average Precision", _fmt(average_precision)]],
        ),
        "",
        "## 5. 交叉验证（训练集，5 折）",
        "",
        _table(
            ["指标", "均值", "标准差"],
            [[name, _fmt(mean), _fmt(std)] for name, mean, std in cv_rows],
        ),
        "",
        "## 6. 阈值、代价与曲线",
        "",
        "- 代价假设：FN=10、FP=1（教学假设，不是平台规则）。",
        f"- 代价最优阈值：{_fmt(threshold)}；单样本期望代价：{_fmt(cost)}。",
        f"- 混淆矩阵：TP={confusion['tp']}，FP={confusion['fp']}，"
        f"FN={confusion['fn']}，TN={confusion['tn']}。",
        "- 图路径基准：`code/shiguang/foundation/ch29/`。",
        "- 本报告不自动生成图；交付前先运行 `python make_figures.py --full`。",
        "- ROC/PR：运行 `python make_figures.py --full`，"
        "输出 `exports/ch29/fig-29-2-roc-pr-*.svg`。",
        "- 代价曲线：同样输出 `exports/ch29/fig-29-4-threshold-cost-*.svg`。",
        "",
        "## 7. 回归任务的测试集（只报一次）",
        "",
        _table(
            ["基线", "MAE", "MSE", "RMSE", "R²", "MAPE (%)"],
            [
                [name, _fmt(a), _fmt(b), _fmt(c), _fmt(d), _fmt(e)]
                for name, a, b, c, d, e in test_rows
            ],
        ),
        "",
        "## 8. 结论与边界",
        "",
        "- 能说：在本合成样本、本切分与本规则基线下，各指标的相对表现。",
        "- 不能说：平台真实成交效果、因果结论、P1 上线效果、公平性结论。",
        "- 下一步：第 30 章用线性/逻辑回归学一个分数，与本章规则基线比较。",
        "",
    ]
    return "\n".join(parts)


def write_report(path: str | Path, text: str) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out
