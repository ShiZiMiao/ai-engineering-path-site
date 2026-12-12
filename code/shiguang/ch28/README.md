# 第 28 章：特征工程教学样本

本目录是《AI 工程之路》基础·上第 28 章的示例代码，包含：

- `data.py`：生成 240 行同型号键盘挂牌的合成教学样本；
- `quality.py`：数据质量报告、基础清洗与按日期切分；
- `features.py`：缺失处理、类别/时间/文本特征与 min-max 缩放；
- `pipeline.py`：切分、`lstsq` 读数与泄漏诊断；
- `main.py`：命令行入口（`table` / `quality` / `features` / `pipeline` / `leak` / `check`）；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：pytest；`test_practice.py` 默认 skip。

数据为合成教学数据，不是拾光集市真实成交，也不代表平台规模；不用于 P1 真实定价。

## 运行

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py table
python main.py quality
python main.py features
python main.py pipeline
python main.py leak
python main.py check
python -m compileall -q .
ruff check .
ruff format --check .
pytest
```

如果不想激活虚拟环境，也可以直接用：

```powershell
.\.venv\Scripts\python.exe main.py quality
```

安装依赖需要联网一次；运行时不联网，不需要 GPU 或 API key。

## 预期输出

本机复跑值：原始 240 行、234 个唯一 ID、51 行有缺失、229 行清洗后、按日期切 137/47/45；4 组完全重复、2 组同 ID 冲突；异常为价格 9999/9、使用月数 −3/240。

`python main.py table` 打印前 8 行与字段类型。

`python main.py quality` 打印三段：

1. 原始表计数：行数、唯一 ID、完全重复、同 ID 冲突、缺失、别名、异常值、日期范围；
2. 清洗后计数：去除完全重复/同 ID 冲突/缺失日期后的行数与剩余缺失；
3. 时间切分：按日期 60/20/20 的 train/val/test 行数与日期顺序检查。

`python main.py features` 打印 train/val/test 的特征形状与列名；`pipeline` 打印特征列数、去异常后的训练/验证行数与 train/val MSE；`leak` 打印目标泄漏、插补中位数对比、随机与时间切分的诊断读数；`check` 跑关键不变量。

计数以本机复跑为准；MSE 会随异常处理和代码版本变化，以实际输出为准。

## 数据边界

- 240 行、9 字段、`seed=42`、`listing_id` 为 `F0001`–`F0240`；
- 只含已成交挂牌，不代表成交率；
- 缺失/异常/重复/别名是教学注入，不是平台规则；
- `listed_price` / `sold_price` 不是案例圣经 §6.1 的 `price`，也不是 §6.3 的 `unit_price`；
- `listed_at` 是 18 个月教学时间窗，不是订单 `created_at`；
- 不写入 `products.csv` / `orders.csv`，不用于 P1。

## 后续

复跑命令见上；`review-record.md` 记录本轮改动、复跑口径与验证状态。
