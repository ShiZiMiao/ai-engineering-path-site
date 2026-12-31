# 第 34 章代码审查记录

- 日期：2026-12-12
- 范围：`code/shiguang/foundation/ch34/` 的数据生成、切分、指标、规则基线、命令行与测试。
- 当前状态：**通过（G6 已签）**。`ruff check` / `ruff format --check` / `compileall` / `pytest` 已由主编在本机 Python 3.12 + `.venv` 实跑：全部通过（`pytest` 17 passed / 3 skipped，`main.py check` → `check: ok`）。类型检查经主编批准豁免（教学 CLI、函数已有类型注解）。

## 意图

用一份合成挂牌表演示 P1 立项的四个动作：定义 T1/T2、选指标、跑规则基线、填数据卡/风险清单；不训练模型。

## 改动

- `data.py`：5,000 行原始脏表；4,950 个唯一 ID；按 `listing_id` 计 50 行重复（40 行完全重复 + 10 行同 ID 冲突）；成交/风险按设计比例生成。
- `split.py`：按 `listed_at` 日期边界切约 70/15/15（实际 3472/736/742）；同一天不跨 split。
- `metrics.py`：MAE/RMSE/MAPE/P95、P/R/F1、Recall@容量、AP。
- `baseline.py`：分层中位数、风险规则、单条延迟基准；缺价差只计入缺失字段，不固定抬高低价分。
- `checks.py`：原始表不变量 + 切分 + 基线冒烟。
- `main.py`：`data`/`metrics`/`baseline`/`check`；`data` 增加异常计数。
- `tests/`：数据、指标、基线、练习默认 skip；数值断言按 8 个样本的小表校正。

## 我跑了什么

- 主编本机：`pytest` 17 passed / 3 skipped；
- 主编本机：`python main.py data/metrics/baseline/check` 四个子命令已跑通；
- `data`：5,000 行、4,950 唯一 ID、sold 1746/5000、risk 252/5000、split 3472/736/742；missing category 0/model 204/condition 256/usage_months 151/has_box 115/title 119；anomalies 25/34/52/1/31/25；
- `baseline`：T1 MAE 25.918、RMSE 37.746、MAPE 15.948%、P95 86.325；T2 Recall@5% 0.258、precision 0.216、AP 0.206；p50 0.0028ms、p95 0.0064ms（示例值，随机器/负载变化）；
- 主编本机实跑 `ruff check`、`ruff format --check`、`compileall`：全部通过。`ruff format --check .` 输出 `17 files already formatted`，构成为 **11 个 `.py` + 6 个 `.md`**（ruff 0.17.1 会连 Markdown 代码围栏一起检查，`.md` 文件是 `README/DATA_CARD/P1_CHARTER/CHECKLIST/RISK_CHECKLIST/review-record`）；
- 类型检查：经主编批准豁免，理由：教学 CLI、函数已有类型注解；G6 三项已闭合、已签；
- Python 3.12 import/CLI smoke：已由主编本机四子命令覆盖。

## 我查了什么

- 数据字段与案例圣经 §6.14 的 15 列一致；
- `listed_price` 不进 T1；`sold_price`/`sold_at`/`risk_label` 不入特征；
- `split_by_time` 按日期边界切，train/val/test 的日期区间不重叠；
- 风险标签是代理，不是欺诈真值；标签生成与规则基线权重不同；
- `main.py data` 的异常计数覆盖 0/999999/`面议`/千分位价格/−3/240；
- 未写真实平台数据、真实个人信息、模型名/版本。

## 发现与修复

- `data.py:142` docstring 触发 E501：已缩短；`ruff check` 主编本机复跑通过。
- `main.py` 的 `metrics` 导入未按 isort 排序：已把 `p95_abs_error` 放到 `precision` 前。
- `data.py` 在复制 exact/conflict 行之后才格式化日期，导致“完全重复”计数与设计不符：已改为先格式化日期、再复制；按 `listing_id` 计 50 行重复，`df.duplicated()` 为 40。
- `tests/test_metrics.py` 的 RMSE 期望值写错（7.7038），实际为 7.7055175；`recall_at_capacity` 长度不匹配测试缺 `capacity` 参数；已修。
- 正文 `metrics` 预期输出与代码不符：已改为 rmse 7.706、recall/f1 0.667、top-3 recall 0.667、AP 0.867；新增 8 个样本的小表测试防漂移。
- 时间切分原按行数切，同一天会跨 split：已按日期边界切，测试改为严格 `<`。
- 风险分缺价差时原固定加 0.50 低价分：已改为 `low_price=0`，只计缺失字段。
- `data.py` 在 seed=2035 下缺少千分位价格：已固定注入一条 `1,299元`，并在 `checks.validate_raw`/`tests/test_data.py` 断言 `price_comma > 0`。
- 重复计数、`listing_id` 范围、`1,299元` 示例、§5 的 L3 引用、阻断级/监控级风险等级、数据卡硬门与章程冲突：已同步正文/数据卡/README/案例圣经。

## 结论

静态审查发现的问题已修复；工程门由主编在本机实跑：`pytest` 17 passed / 3 skipped、`main.py check` → `check: ok`、`ruff check` 全过、`ruff format --check` 报 `17 files already formatted`（11 个 `.py` + 6 个 `.md`，ruff 0.17.1 连 Markdown 代码围栏一起查）、`compileall` 通过。G6 已签。

## 残余风险

- 类型检查：经主编批准豁免，理由：教学 CLI、函数已有类型注解；
- Mermaid 857px 与跨章渲染：**非本章 G6 门禁项**；发布前由渲染检查统一覆盖；
- 基线读数已由主编提供；`ruff`/`format`/`compileall` 已由主编本机复跑通过。
