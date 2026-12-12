# 第 34 章：P1 立项——定价与风险

本目录是《AI 工程之路》基础·上第 34 章的示例代码。它用一份运行时生成的
5,000 行合成挂牌表，演示 P1 的任务定义、指标、规则基线与立项门。
数据不是平台真实挂牌/成交，也不是风控系统；口径见
`docs/case-shiguang.md` §6.14。

## 文件

- `data.py`：5,000 行原始脏表生成器（5,000 行、4,950 个唯一 ID、按 `listing_id` 计 50 行重复）；
- `split.py`：按 `listed_at` 日期边界切约 70/15/15（实际 3472/736/742）；
- `metrics.py`：MAE/RMSE/MAPE/P95、P/R/F1、容量约束 Recall、AP；
- `baseline.py`：分层中位数定价基线 + 透明风险分 + 单条延迟基准；
- `checks.py`：原始表不变量、时间切分、基线冒烟；
- `main.py`：命令行入口；
- `practice.py`：3 个必做 TODO（MAPE / Recall@容量 / 低价规则）；
- `tests/`：数据/指标/基线/练习；
- `P1_CHARTER.md`：1–2 页项目章程（本章主交付物）；
- `DATA_CARD.md`：P1 数据卡；
- `RISK_CHECKLIST.md`：P1 风险清单；
- `CHECKLIST.md`、`review-record.md`：工程门与 AI 代码审查记录。

## 安装

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## L1：先看数据，再跑基线

```powershell
python main.py data
python main.py metrics
python main.py baseline
python main.py check
```

`data` 打印 `(5000, 15)`、4,950 个唯一 ID、按 `listing_id` 计 50 行重复、成交比例、
`risk_label` 基率、缺失计数、异常计数（0/999999/`面议`/千分位价格/−3/240）、
日期窗口与 train/val/test 规模（实际 3472/736/742）；
`metrics` 用 8 个样本的小表打印 MAE/RMSE/MAPE、P/R/F1、top-3 容量指标与 AP；
`baseline` 只在 **val** 上报告定价与风险基线，并打印单条延迟；
`check` 断言行数/列名/唯一 ID/成交与风险基率/时间切分，并做基线冒烟。
输出中的数字以本机复跑为准；未复跑处正文标“按本机复读数回填”。

可选落盘原始表，便于用编辑器查看脏值；`data/` 已在 `.gitignore` 中：

```powershell
python main.py data --write data/listings.csv
```

## L2：改指标、改规则、写章程

- 在 `practice.py` 填 3 个 TODO（含规则基线组件 `low_price_flag`），去掉 `tests/test_practice.py` 对应 `skip`；
- 在 `baseline.py` 调 `MIN_GROUP`、风险规则权重或 `LEVELS`，重跑 `baseline`；
- 按 `P1_CHARTER.md` 的十一栏写自己的章程，数字必须来自 `baseline`/`check`；
- 填 `DATA_CARD.md` 与 `RISK_CHECKLIST.md`，缺证据写“待补”。

## L3（可跳过）

本章 L3 是分析题（分组误差/代理检查、配对 bootstrap、延迟预算），
正文 §5 的 L3 小节给最小分组片段；不新增独立脚本。

## 测试与工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

类型检查：经主编批准豁免，理由：教学 CLI、函数已有类型注解；G6 仅待 ruff/format/compileall。

## 数据口径

- 5,000 行 × 15 列；4,950 个唯一 `listing_id`；按 `listing_id` 计 50 行重复：
  40 行完全重复 + 10 行同 ID 冲突（`df.duplicated()` 为 40）；`seed=2035`；
- 18 个自然月：2024-07-01–2025-12-31；
- 成交设计比例 35%（30–40% 容差）；未成交行 `sold_price`/`sold_at` 为空；
- `risk_label` 是“建议人工复核”的代理标签，设计基率 5%（4–6% 容差）；
- 按 `listed_at` 的日期边界切约 70/15/15（实际 3472/736/742；同一天不跨 split）；test 封存到第 36 章；
- 合成教学数据，不是平台真实挂牌/成交/规模；不是欺诈/纠纷标签；无 PII；
- 代码许可：MIT，见本目录 `LICENSE`；数据无第三方许可。

## 边界

- 不做自动改价、自动下架、封号、差别定价；欺诈/纠纷预测不在 P1；
- 不写平台规则、真实价格、真实卖家/买家信息；
- 基线只做最小归一化；完整特征工程、模型、对比实验在第 35 章；
- 评测只到 val；test 只在第 36 章最终报告使用一次。
