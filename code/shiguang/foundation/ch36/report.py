"""生成/校验 P1 评测报告：结论、口径、T1 test、T2 val、切片、限制、复现。

报告是交付物，不是 notebook 输出；`python main.py test` 写
`reports/test_run.json`，本模块把它渲染成 `REPORT.md`。
"""

from __future__ import annotations

import json
from pathlib import Path

from final_eval import T2_VAL_HISTORY
from p1config import REPORT_NOTES_PATH, REPORT_PATH

REQUIRED_SECTIONS = (
    "## 1. 结论",
    "## 2. 数据与口径",
    "## 3. T1 test 结果",
    "## 4. T2 val 结果与不进入上线",
    "## 5. 切片与 badcase",
    "## 6. 限制与不能下的结论",
    "## 7. 复现",
)


def _fmt(value: object, digits: int = 3) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _pct(value: object, digits: int = 1) -> str:
    if isinstance(value, float):
        return f"{value * 100:.{digits}f}%"
    return str(value)


def _test_section(test_run: dict[str, object]) -> str:
    model = test_run["model"]
    baseline = test_run["baseline"]
    boot = test_run["bootstrap"]
    latency = test_run["latency"]
    return "\n".join(
        [
            "## 3. T1 test 结果",
            "",
            f"- test 行数：{test_run['n_test']}；已成交行：{test_run['n_sold']}",
            f"- 冻结模型：`{test_run['model_version']}`",
            "",
            "| 模型 | MAE | RMSE | P95 绝对误差 | MAPE |",
            "|---|---:|---:|---:|---:|",
            f"| 分层中位数基线 | {_fmt(baseline['mae'])} | {_fmt(baseline['rmse'])} | "
            f"{_fmt(baseline['p95_abs_error'])} | {_fmt(baseline['mape'], 2)}% |",
            f"| HistGBM | {_fmt(model['mae'])} | {_fmt(model['rmse'])} | "
            f"{_fmt(model['p95_abs_error'])} | {_fmt(model['mape'], 2)}% |",
            "",
            f"- 与基线差：{_fmt(test_run['diff'])} 元（相对 {_pct(test_run['relative'])}）",
            f"- 配对 bootstrap 95% 区间：[{_fmt(boot['low'])}, {_fmt(boot['high'])}]，"
            f"n_boot={boot['n_boot']}",
            f"- 单条 P95 延迟：{_fmt(latency['p95_ms'], 3)} ms（上限 200 ms）",
            f"- 护栏：RMSE/P95 不劣于基线 = {test_run['guardrails_ok']}；"
            f"延迟达标 = {test_run['latency_ok']}",
            "",
            f"**判定：{test_run['decision']}**（目标 MAE ≤ {_fmt(test_run['target_mae'])}，"
            f"最小可接受 ≤ {_fmt(test_run['min_mae'])}）",
            "",
        ]
    )


def _t2_section() -> str:
    hist = T2_VAL_HISTORY
    return "\n".join(
        [
            "## 4. T2 val 结果与不进入上线",
            "",
            "T2 只报第 35 章 val 读数；test 未开箱，留给下一轮。",
            "",
            "| 模型 | Recall@5% | 精确率 | 误报数 | AP |",
            "|---|---:|---:|---:|---:|",
            f"| 透明风险分基线 | {_fmt(hist['baseline_recall'])} | "
            f"{_fmt(hist['baseline_precision'])} | {hist['baseline_fp']} | "
            f"{_fmt(hist['baseline_ap'])} |",
            f"| {hist['best_model']}（诊断） | {_fmt(hist['best_model_recall'])} | — | — | — |",
            f"| 随机森林（诊断） | {_fmt(hist['forest_recall'])} | — | — | — |",
            f"| HistGBM（诊断） | {_fmt(hist['hist_recall'])} | — | — | — |",
            "",
            "只列三个诊断模型的 Recall；精确率/误报/AP 完整表见第 35 章。",
            "",
            f"暂定线 Recall ≥ {_fmt(hist['target_recall'])}；最好模型 "
            f"{_fmt(hist['best_model_recall'])} 未过线。",
            "",
            "**决定：保留基线/规则兜底，T2 不进入上线，test 未开箱。**",
            "",
        ]
    )


def _slice_section(test_run: dict[str, object]) -> str:
    slices = test_run.get("slices", [])
    badcases = test_run.get("badcases", [])
    lines = [
        "## 5. 切片与 badcase",
        "",
        "切片先看 n，再看差值；n 小于 30 的切片只写样本不足。",
        "",
        "| 价格段 | n | 基线 MAE | 模型 MAE | 差值 |",
        "|---|---:|---:|---:|---:|",
    ]
    if slices:
        for row in slices:
            lines.append(
                f"| {row['band']} | {row['n']} | {_fmt(row['baseline_mae'])} | "
                f"{_fmt(row['model_mae'])} | {_fmt(row['diff'])} |"
            )
    else:
        lines.append("| 未生成 | — | — | — | — |")
    lines.extend(
        [
            "",
            "test top 5 badcase（按绝对误差排序；"
            "val 的 10 个 badcase 见第 35 章 `ERROR_ANALYSIS.md`）：",
            "",
            "| listing_id | 品类/型号 | 成交价 | 预测 | 绝对误差 | 字段 | 归因 | 下一步 |",
            "|---|---|---:|---:|---:|---|---|---|",
        ]
    )
    if badcases:
        for row in badcases:
            lines.append(
                f"| {row['listing_id']} | {row['category']}/{row['model']} | "
                f"{_fmt(row['sold_price'], 0)} | {_fmt(row['pred'], 1)} | "
                f"{_fmt(row['abs_err'], 1)} | {row.get('field', '—')} | "
                f"{row.get('attribution', '待人工归因')} | {row.get('next_action', '待补')} |"
            )
    else:
        lines.append("| 未生成 | — | — | — | — | — | — | — |")
    lines.append("")
    return "\n".join(lines)


def _notes_section() -> str:
    """人工归因/下一轮动作写在 REPORT_NOTES.md；test 重跑不覆盖它。"""
    if REPORT_NOTES_PATH.exists():
        text = REPORT_NOTES_PATH.read_text(encoding="utf-8").strip()
        if text:
            return "\n".join(["## 8. 人工补充（REPORT_NOTES.md）", "", text, ""])
    return "\n".join(
        [
            "## 8. 人工补充（REPORT_NOTES.md）",
            "",
            "（无。把 badcase 归因、下一轮动作写进 `REPORT_NOTES.md`；`test` 重跑不会覆盖它。）",
            "",
        ]
    )


def render_report(freeze: dict[str, object], test_run: dict[str, object]) -> str:
    lines = [
        "# P1 评测报告（T1 参考价 / T2 风险提示）",
        "",
        f"<!-- test_run: {test_run.get('run_id', 'unknown')} -->",
        f"> 生成时间：{freeze['frozen_at']}；冻结 commit：`{freeze['git_commit']}`；"
        f"模型：`{freeze['model_version']}`。",
        "> 数据是合成教学挂牌表，不是平台真实挂牌/成交；`risk_label` 是代理标签。",
        "",
        "## 1. 结论",
        "",
        f"- T1：test 判定 **{test_run['decision']}**；"
        f"MAE {_fmt(test_run['model']['mae'])}，基线 {_fmt(test_run['baseline']['mae'])}。",
        f"- 与基线差：{_fmt(test_run['diff'])} 元"
        f"（相对 {_pct(test_run['relative'])}，负值表示模型更好）。",
        "- T2：val 未达标，保留基线/规则兜底，不进入上线，test 未开箱。",
        "- 限制摘要：T1 只含成交行；T2 是代理标签；未做公平性审计；test 仅评 T1 一次。",
        "- 交付范围：T1 参考价 CLI + 评测报告 + 复现清单；T2 只交付规则提示。",
        "",
        "## 2. 数据与口径",
        "",
        "- 原始表：5,000 × 15，`seed=2035`；4,950 个唯一 `listing_id`，50 行重复在切分前去重；"
        "切分 train/val/test = 3472/736/742。",
        f"- test 行数：{freeze['n_test']}；T1 只用已成交行，`listed_price` 不进 T1。",
        f"- 验收线：目标 MAE ≤ {_fmt(freeze['t1_target_mae'])}，"
        f"最小可接受 ≤ {_fmt(freeze['t1_min_mae'])}（教学线，不是平台规则）。",
        f"- T2 复核容量：{_pct(freeze['t2_capacity'])}；阈值 {_fmt(freeze['t2_threshold'], 3)}"
        f"（val 定，test 不重算；规则分不是 0–1 概率）。",
        f"- 冻结指纹：charter `{freeze['charter_sha256'][:12]}…`；"
        f"artifact `{freeze['artifact_sha256'][:12]}…`；"
        f"test split `{freeze['test_split_sha256'][:12]}…`。",
        "",
        _test_section(test_run),
        _t2_section(),
        _slice_section(test_run),
        "## 6. 限制与不能下的结论",
        "",
        "- T1 只用已成交行，不代表未成交挂牌的定价表现。",
        "- `risk_label` 是“建议人工复核”的代理标签，不是欺诈/纠纷真值。",
        "- 卖家历史是独立教学快照，不是 as-of 特征；同一卖家可能跨 split。",
        "- test 已成交行有限，切片/区间只作描述，不写成因果或公平结论。",
        "- 数据没有受保护属性；未做公平性审计，不能下公平性结论。",
        "- 不能把参考价写成“平台定价”，不能把风险提示写成“处罚依据”。",
        "",
        "### 下一轮动作",
        "",
        "| 动作 | owner | 复查时间 |",
        "|---|---|---|",
        "| T2 先补特征/标签，再谈模型；不靠降线 | 算法 | 下一轮 freeze 前 |",
        "| T1 高价段补样本/检查树容量 | 算法 | 下一轮 test 前 |",
        "| 数据卡/风险清单更新状态与证据 | 数据 owner | 2026-12-31 |",
        "",
        "## 7. 复现",
        "",
        "- 复现清单：`REPRODUCIBILITY.md`；机器可读清单：`manifest.json`。",
        "- 重跑命令：`python main.py train` → `freeze` → `test` → `report` → `repro`。",
        '- test 只跑一次；重跑需 `--rerun "reason"`，并追加到 `TEST_RUNS.md`。',
        "",
        _notes_section(),
    ]
    return "\n".join(lines)


def write_report(
    freeze: dict[str, object],
    test_run: dict[str, object],
    output_path: Path = REPORT_PATH,
) -> Path:
    output_path.write_text(render_report(freeze, test_run), encoding="utf-8")
    return output_path


def write_template(output_path: Path = REPORT_PATH) -> Path:
    """没有 test 读数时写模板；模板不能通过 `check_report`，避免假交付。"""
    text = """# P1 评测报告（T1 参考价 / T2 风险提示）

<!-- test_run: not-run -->
> 状态：test 未运行。运行 `python main.py freeze` 与 `python main.py test` 后，
> 本文件由 `report.py` 重新生成；不要把模板当交付物。

## 1. 结论

- T1：未运行。
- T2：val 未达标，保留基线/规则兜底，不进入上线，test 未开箱。
- 交付范围：未完成。

## 2. 数据与口径

- 原始表：5,000 × 15；4,950 个唯一 `listing_id`；3472/736/742。
- test 未开箱。

## 3. T1 test 结果

未运行。

## 4. T2 val 结果与不进入上线

T2 只报第 35 章 val 读数；test 未开箱。

## 5. 切片与 badcase

未运行。

## 6. 限制与不能下的结论

- 报告未生成，不能下任何交付结论。

## 7. 复现

- 先运行 `python main.py train`、`freeze`、`test`、`repro`。
"""
    output_path.write_text(text, encoding="utf-8")
    return output_path


def check_report(path: Path = REPORT_PATH) -> list[str]:
    problems: list[str] = []
    if not path.exists():
        return [f"缺少 {path}"]
    text = path.read_text(encoding="utf-8")
    for section in REQUIRED_SECTIONS:
        if section not in text:
            problems.append(f"缺少章节：{section}")
    if "TODO" in text:
        problems.append("报告里仍有 TODO")
    if "<!-- test_run: not-run -->" in text or "未运行" in text:
        problems.append("报告未包含正式 test 运行；先 freeze + test")
    if "<!-- test_run: " not in text:
        problems.append("报告缺少 test_run 标记")
    if "与基线差" not in text:
        problems.append("结论缺少绝对差/相对差")
    return problems


def load_test_run(report_dir: Path) -> dict[str, object] | None:
    path = report_dir / "test_run.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
