"""第 31 章一页模型报告：验证集对照、解释、测试集只报一次。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def _md_table(frame: pd.DataFrame) -> str:
    """不依赖 tabulate 的最小 Markdown 表；浮点保留三位。"""
    columns = list(frame.columns)
    lines = ["| " + " | ".join(columns) + " |"]
    lines.append("|" + "|".join(["---"] * len(columns)) + "|")
    for _, row in frame.iterrows():
        cells: list[str] = []
        for column in columns:
            value = row[column]
            if isinstance(value, float):
                cells.append(f"{value:.3f}")
            else:
                cells.append(str(value))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _conclusion(val_reg: pd.DataFrame, best_name: str) -> str:
    best_mae = float(val_reg.loc[val_reg["model"] == best_name, "mae"].iloc[0])
    linear = float(val_reg.loc[val_reg["model"] == "linear regression", "mae"].iloc[0])
    if best_name == "linear regression":
        return (
            "本章验证集上线性回归的 MAE 最低；树/森林/GBDT 没有赢。"
            "这不是“树模型没用”，而是这份合成数据的生成式没有特征交互项，"
            "线性模型本来就贴近真实关系。结论应写成“线性基线已够用，"
            "树模型留作分段规则与解释工具”，不要为了用树而用树。"
        )
    if best_mae >= linear:
        return (
            f"本章验证集上 {best_name} 的 MAE 最低，但没有低于线性回归；"
            "差异可能来自随机种子/小样本波动，不能据此宣布树模型更强。"
        )
    return (
        f"本章验证集上 {best_name} 的 MAE 低于线性回归；"
        "这是同一 train/val/test 下的教学对照，不是 P1 验收，"
        "也不能证明树模型在所有数据上都更好。"
    )


def build_report(
    *,
    n_rows: int,
    positive_rate: float,
    split_sizes: dict[str, int],
    clip_hits: dict[str, int],
    val_reg: pd.DataFrame,
    val_cls: pd.DataFrame,
    test_reg: pd.DataFrame,
    test_cls: pd.DataFrame,
    best_name: str,
    importance: pd.DataFrame,
    shap_global: pd.DataFrame,
) -> str:
    """拼出一页报告；所有数字来自本次运行，不抄上一章。"""
    lines: list[str] = []
    lines.append("# 第 31 章模型报告（树模型）\n")
    lines.append("> 合成教学数据，不是拾光集市真实成交；不用于 P1 真实定价。")
    lines.append("> 本文件由 `python main.py report` 生成；test 只在最后一节出现一次。\n")

    lines.append("## 1. 任务与数据\n")
    lines.append("- 回归主线：预测 `sold_price`。")
    lines.append("- 分类同构对照：预测 `is_deep_discount = sold_price / listed_price < 0.80`。")
    lines.append(f"- 样本：{n_rows} 行；正例比例 {positive_rate:.1%}。")
    lines.append(
        f"- 切分：train={split_sizes['train']}，val={split_sizes['val']}，"
        f"test={split_sizes['test']}；按 `listed_at` 排序后 60/20/20。"
    )
    lines.append("- 特征：9 列；树模型不做 z-score，沿用第 30 章编码。")
    lines.append(
        f"- 成交价截断：触底 {clip_hits['at_floor']} 行、触顶 "
        f"{clip_hits['at_ceiling']} 行，合计 {clip_hits['clip_hits']} 行。"
    )
    lines.append("- 生成式无特征交互项；有 `clip(30,500)` 截断和取整。\n")

    lines.append("## 2. 协议\n")
    lines.append("- 调参、选模型、早停、阈值选择只用 train/val。")
    lines.append("- test 只在第 6 节报一次；本章是第三次使用同一 test，仅作教学对照。")
    lines.append("- 指标口径与第 29/30 章一致；分类阈值固定 0.500（规则基线除外）。\n")

    lines.append("## 3. 验证集：回归\n")
    lines.append(_md_table(val_reg))
    lines.append("")
    lines.append(_conclusion(val_reg, best_name))
    lines.append("")

    lines.append("## 4. 验证集：分类同构对照\n")
    lines.append(_md_table(val_cls))
    lines.append("")
    lines.append("分类只展示“把方差换成 Gini、叶节点投票”的同构行为；不另做网格搜索。\n")

    lines.append("## 5. 解释\n")
    if len(importance):
        lines.append("### 不纯度重要性 vs 置换重要性\n")
        lines.append(_md_table(importance))
        lines.append("")
        lines.append("排序不一致是正常的：不纯度重要性看模型内部的分裂收益，")
        lines.append("置换重要性看验证集上打乱一列后 MAE 变差多少；相关特征会互相分摊。\n")
    else:
        lines.append("重要性未运行。\n")
    if len(shap_global):
        lines.append("### SHAP 全局重要性（mean |SHAP|）\n")
        lines.append(_md_table(shap_global))
        lines.append("")
        lines.append("SHAP 解释的是模型输出，不是现实因果；局部 waterfall 见命令输出。\n")
    else:
        lines.append("SHAP 未安装或未运行；安装 `shap` 后重跑 `python main.py shap`。\n")

    lines.append("## 6. 测试集（只报一次）\n")
    lines.append("### 回归\n")
    lines.append(_md_table(test_reg))
    lines.append("")
    lines.append("### 分类\n")
    lines.append(_md_table(test_cls))
    lines.append("")

    lines.append("## 7. 结论、边界与模型卡\n")
    lines.append("- 本章数据是加性的，树模型不保证赢线性；以第 3 节读数为准。")
    lines.append("- 树的优势是分段规则、轴对齐切分和可解释性，不是自动提分。")
    lines.append("- 随机森林降方差，GBDT 逐棵纠错；两者都要用验证集控制复杂度。")
    lines.append("- SHAP/重要性只解释模型，不证明因果；上线前要回到业务核对。")
    lines.append("- 第 29 章已用同一 test 做规则基线，第 30 章用于最终模型一次；")
    lines.append("  本章第三次仅作教学对照，不是独立验收；严格项目应重新切分留出集。")
    lines.append("- 本教学样本不用于 P1 真实定价；P1 的数据卡与验收在 34–36 章。\n")
    lines.append("**模型卡（简版）**")
    lines.append("- 用途：教学对照与解释演示，不用于真实定价/风控决策。")
    lines.append("- 数据：合成 360 行；无 PII；无第三方数据许可问题。")
    lines.append("- 特征：9 列，来自第 28/30 章；不做缩放。")
    lines.append("- 指标：MAE/RMSE/R²（回归）；P/R/F1/ROC-AUC（分类）。")
    lines.append("- 限制：小样本、同一 test 多次使用、无因果结论、无公平性评估。\n")
    return "\n".join(lines)


def write_report(path: Path, text: str) -> Path:
    """写报告到 exports/；目录不存在时创建。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
