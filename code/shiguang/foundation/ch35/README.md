# 第 35 章：P1 实现——特征、模型与实验

本目录是《AI 工程之路》本书前半第 35 章的示例代码。它把第 34 章的 P1 章程
接成一条可复跑管线：合成挂牌表 → 特征契约 → T1/T2 特征表 → 基线/线性/树
→ val 对比 → 误差分析。数据不是平台真实挂牌/成交，也不是风控系统；
口径见 `docs/case-shiguang.md` §6.14。

## 与第 34 章的关系

- `data.py`、`split.py`、`metrics.py`、`baseline.py`、`checks.py` 从
  `code/shiguang/foundation/ch34/` 复制，保证本章目录可独立运行；同 `seed=2035`、
  同切分（3472/736/742）。
- `baseline.py` 在复制后加了一处：T2 风险分把 `0`/`999999` 等无效挂牌价按
  缺失处理，与特征表 `price_invalid` 同口径；T1 分层中位数基线不变。
- `tests/test_data.py`、`test_metrics.py`、`test_baseline.py` 也是同源复制，
  用来防“复制走样”。
- 不跨章 `import`；README 与正文都注明同源关系。

## 文件

- `features.py`：特征契约与设计矩阵；T1 只用商品属性，T2 加价差/卖家/标题；
- `models.py`：固定超参的线性/逻辑、随机森林、HistGBM；
- `compare.py`：基线/模型对比、消融、容量扫描、单条延迟；
- `analysis.py`：切片、残差、badcase、配对 bootstrap、seen/unseen seller；
- `main.py`：命令行入口；
- `make_figures.py`：生成图 35.2（按价格段的 MAE，浅/深 SVG）；
- `practice.py`：3 个必做 TODO（价差、标题长度、分组 MAE）；
- `tests/`：数据/指标/基线/特征/模型/分析/练习；
- `FEATURES.md`：特征契约（本章主交付物之一）；
- `EXPERIMENT_LOG.md`：实验记录与本次运行结果；
- `ERROR_ANALYSIS.md`：误差分析与本次结果；
- `CHECKLIST.md`、`review-record.md`：工程门与 AI 代码审查记录。

## 安装

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## L1：先看特征，再跑对比

```powershell
python main.py features
python main.py compare
python main.py errors
```

`errors` 默认打印 top 10；T2 漏报/误报各 5 个时用 `python main.py errors --top 5`。
`gap_missing=1` 的 val 切片只有 13 行、0 个正例，`seller_scope=unseen` 只有 5 行、
0 个正例；这两组只能报计数，不能据此写漏报/公平性结论。

- `features` 打印 T1/T2 特征表形状、特征数、缺失计数、NaN 与泄漏检查；
- `compare` 只在 **val** 上报告基线/线性/树的主指标、护栏与单条 P95 延迟；
- `errors` 打印切片、badcase 与 T1 配对 bootstrap 区间。

数字以本机复跑为准；正文列出的读数来自主编本机（sklearn 1.10.0）。

## L2：消融、误差分析与工程门

```powershell
python main.py ablation
python main.py capacity
python main.py check
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

- `ablation`：T1 去型号/缺失指示/使用月数+配件/成色，T2 去价差/卖家/标题/型号；
- `capacity`：T2 复核容量 2%–10% 的敏感性，不重选业务容量；
- `check`：数据不变量、切分、基线读数、特征泄漏、模型冒烟；test 只做长度断言。

## 图 35.2

```powershell
python main.py figures
```

默认写到 `book/assets/images/ch35/fig-35-2-error-by-price-light.svg` 与
`-dark.svg`；也可用 `--out` 指定目录。matplotlib 只用于这一张图，
不引入 seaborn/plotly。

## 数据口径

- 5,000 行 × 15 列；4,950 个唯一 `listing_id`；按 `listing_id` 计 50 行重复
  （40 行完全重复 + 10 行同 ID 冲突）；`seed=2035`；
- 18 个自然月：2024-07-01–2025-12-31；按 `listed_at` 日期边界切约 70/15/15
  （实际 3472/736/742）；test 封存到第 36 章；
- T1 只用已成交行，标签 `sold_price`；`listed_price` 不进 T1；
- T2 用全部行，标签 `risk_label`（“建议人工复核”的代理标签，不是欺诈真值）；
  主对比的价差用第 34 章冻结的基线参考价；
- 合成教学数据，不是平台真实挂牌/成交/规模；无 PII；代码 MIT，见 `LICENSE`。

## 边界

- 不做自动改价、自动下架、封号、差别定价；不做欺诈/纠纷判定；
- 不做 SHAP 业务解释、阈值调优、实验追踪清单（第 36 章）；
- test 只在第 36 章最终报告使用一次；本章的建模/评估命令不读 test 特征/标签；
  `check` 的全表完整性断言会统计含 test 行的计数，但不建 test 特征、不做模型评估；
- 严格按卖家分组切分不在本章做；要改先回第 34 章立项。
