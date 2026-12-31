"""第 30 章模型报告：把数据、基线、两个模型与调优结果写成 Markdown。"""

from __future__ import annotations

from pathlib import Path


def _fmt(value: float) -> str:
    if value != value:  # NaN
        return "nan"
    return f"{value:.3f}"


def build_report(
    n_rows: int,
    positive_rate: float,
    split_sizes: dict[str, int],
    feature_names: list[str],
    baseline_metrics: dict[str, float],
    baseline_cls: dict[str, float],
    baseline_threshold: float,
    linear_metrics: dict[str, float],
    logistic_ours: dict[str, float],
    logistic_metrics: dict[str, float],
    logistic_threshold: float,
    tuning: dict[str, object],
) -> str:
    """生成一页报告；数字全部来自本次运行。"""
    best_params = tuning["best_params"]
    best_params_text = ", ".join(f"{key}={value}" for key, value in best_params.items())
    n_train = split_sizes["train"]
    n_val = split_sizes["val"]
    n_test = split_sizes["test"]
    cv_mean_text = _fmt(float(tuning["cv_mean"]))
    cv_std_text = _fmt(float(tuning["cv_std"]))
    baseline_mae = _fmt(baseline_metrics["mae"])
    baseline_rmse = _fmt(baseline_metrics["rmse"])
    baseline_r2 = _fmt(baseline_metrics["r2"])
    baseline_acc = _fmt(baseline_cls["accuracy"])
    baseline_precision = _fmt(baseline_cls["precision"])
    baseline_recall = _fmt(baseline_cls["recall"])
    baseline_f1 = _fmt(baseline_cls["f1"])
    linear_mae = _fmt(linear_metrics["mae"])
    linear_rmse = _fmt(linear_metrics["rmse"])
    linear_r2 = _fmt(linear_metrics["r2"])
    ours_acc = _fmt(logistic_ours["accuracy"])
    ours_precision = _fmt(logistic_ours["precision"])
    ours_recall = _fmt(logistic_ours["recall"])
    ours_f1 = _fmt(logistic_ours["f1"])
    ours_auc = _fmt(logistic_ours["roc_auc"])
    tuned_acc = _fmt(logistic_metrics["accuracy"])
    tuned_precision = _fmt(logistic_metrics["precision"])
    tuned_recall = _fmt(logistic_metrics["recall"])
    tuned_f1 = _fmt(logistic_metrics["f1"])
    tuned_auc = _fmt(logistic_metrics["roc_auc"])
    baseline_row = f"| 规则 0.85×挂牌价 | {baseline_mae} | {baseline_rmse} | {baseline_r2} |"
    baseline_cls_row = (
        f"| 规则分数（阈值 {baseline_threshold:.3f}） | {baseline_acc} | "
        f"{baseline_precision} | {baseline_recall} | {baseline_f1} |"
    )
    linear_row = f"| 线性回归（从零/sklearn） | {linear_mae} | {linear_rmse} | {linear_r2} |"
    logistic_ours_row = (
        f"| 逻辑回归（从零，阈值 0.5） | {ours_acc} | {ours_precision} | "
        f"{ours_recall} | {ours_f1} | {ours_auc} |"
    )
    logistic_row = (
        f"| 逻辑回归（阈值 {logistic_threshold:.3f}） | {tuned_acc} | "
        f"{tuned_precision} | {tuned_recall} | {tuned_f1} | {tuned_auc} |"
    )
    return f"""# 第 30 章模型报告（运行产物）

> 合成教学数据，不是拾光集市真实成交；不用于 P1 真实定价。

## 1. 任务与数据

- 回归：预测 `sold_price`。
- 分类：预测 `is_deep_discount = sold_price / listed_price < 0.80`。
- 样本：{n_rows} 行，正例比例 {positive_rate:.1%}。
- 切分：train={n_train}，val={n_val}，test={n_test}；
  按 `listed_at` 排序后 60/20/20。
- 特征：{len(feature_names)} 列原始特征，训练时加常数列共 {len(feature_names) + 1} 列。

## 2. 基线

| 模型 | MAE（元） | RMSE（元） | R² |
|---|---:|---:|---:|
{baseline_row}

| 模型 | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
{baseline_cls_row}

## 3. 模型（验证集）

| 模型 | MAE（元） | RMSE（元） | R² |
|---|---:|---:|---:|
{linear_row}

| 模型 | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
{logistic_ours_row}
{logistic_row}

从零逻辑回归若跑满迭代上限，只能写“未确认收敛”；其指标只作方向性对照。

阈值说明：逻辑回归先用 `0.5` 会得到 F1=0（概率集中在 0.26–0.33）；
表中改用验证集按 F1 选的阈值。真实业务应把 F1 换成代价矩阵。

## 4. 调优

- 搜索：`TimeSeriesSplit` + Grid/Random，评分 ROC-AUC。
- 最佳参数：{best_params_text}
- CV 均值/标准差：{cv_mean_text} / {cv_std_text}

## 5. 结论与边界

- 先看验证集是否优于规则基线；没有优于就照实写，不硬推模型。
- 测试集只在最终模型上报告一次；不在测试集上调参。
- 系数是关联，不是因果；线性模型不自动捕捉交互和非线性。
- 概率输出不保证校准；校准检查见第 29 章 L3。
"""


def write_report(path: Path, text: str) -> Path:
    """写 Markdown 报告，自动建父目录。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
