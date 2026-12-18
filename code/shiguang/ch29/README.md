# 第 29 章：模型评估

本目录是《AI 工程之路》基础·上第 29 章的示例代码，包含：

- `data.py`：生成 360 行同型号键盘的合成教学样本（干净版，`seed=2029`）；
- `metrics.py`：手写混淆矩阵、P/R/F1、ROC-AUC、PR-AUC、MAE/MSE/RMSE/R²/MAPE；
- `baseline.py`：分类规则分数、回归规则基线、阈值代价；
- `cv.py`：K 折、分层 K 折、时间序列切分；
- `report.py`：生成 Markdown 评估报告；
- `main.py`：命令行入口（`stats` / `confusion` / `classification` / `roc` / `regression` / `cv` / `threshold` / `calibration` / `report` / `check`）；
- `make_figures.py`：4 组书内图，light/dark；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：pytest；`test_practice.py` 默认 skip。

数据为合成教学数据，不是拾光集市真实成交，也不代表平台规模；不用于 P1 真实定价。

## 运行

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py stats
python main.py confusion
python main.py classification
python main.py roc
python main.py regression
python main.py cv
python main.py threshold
python main.py calibration
python main.py check
python -m compileall -q .
ruff check .
ruff format --check .
pytest
```

L1 至少跑 `stats` / `confusion` / `classification` / `regression`；L2 再跑 `roc` / `cv` / `threshold` / `calibration` / `report` / `check`。

生成书内图（8 行小表）：

```powershell
python make_figures.py --demo
```

用完整样本生成对照图（写到本目录的 `exports/ch29/`，不覆盖书内图）：

```powershell
python make_figures.py --full
```

两种模式都会把 L3 校准可靠性图写到本目录的 `exports/ch29/fig-29-5-calibration-*.svg`；书内只放前 4 组图。

生成评估报告（写到本目录的 `exports/eval_report.md`）：

```powershell
python main.py report
```

`main.py report` 只写 Markdown，不自动生成图；交付报告时先跑 `python make_figures.py --full`，图在 `exports/ch29/`，报告与图一起交付。

如果不想激活虚拟环境，也可以直接用：

```powershell
.\.venv\Scripts\python.exe main.py stats
```

安装依赖需要联网一次；运行时不联网，不需要 GPU 或 API key。

## 预期输出

以下为输出结构，具体数值以本机实际运行为准：

- `stats`：360 行、360 个唯一 ID、`E0001`–`E0360`、日期范围、正例数与比例；
- `confusion`：阈值 0 下的 TP/FP/FN/TN 与 Accuracy/Precision/Recall/F1；
- `classification`：若干分位阈值下的指标表；
- `roc`：ROC 曲线点数、ROC-AUC、Average Precision；
- `regression`：规则基线 `0.85×listed_price` 与均值基线的 MAE/MSE/RMSE/R²/MAPE；
- `cv`：随机/分层 5 折与时间序列 5 切的均值、标准差、每折值；
- `threshold`：FN=10、FP=1 下的代价最优阈值、期望代价、四格；附 Accuracy 最优阈值对照；
- `calibration`：构造伪概率的 Brier score 与可靠性分箱；
- `report`：`exports/eval_report.md`；测试集只在这里报一次；
- `check`：`check: ok`。

正例比例目标 20–25%，可接受 10–35%；若 `stats` 显示 <10% 或 >35%，按正文说明一次性把分类阈值调到 0.78/0.82，记录后再固定。

## 数据边界

- 360 行、9 字段、`seed=2029`、`E0001`–`E0360`、`listed_price` 150–500；
- 干净版：无缺失/异常/重复/别名注入；
- 只含已成交挂牌，不代表成交率，存在样本选择偏差；
- 分类标签 `is_deep_discount = sold_price / listed_price < 0.80` 是派生教学标签，不是平台字段；
- 0.85、0.80、规则权重都是教学参数，不是平台规则；
- 不写入 `products.csv` / `orders.csv`，不用于 P1；
- 无真实个人信息。

## 后续

本目录的指标与 CV 手写实现用于看懂口径；第 30 章会用 `sklearn.metrics`、`cross_val_score`、`GridSearchCV` 对照。复跑与验证状态见 `review-record.md`。
