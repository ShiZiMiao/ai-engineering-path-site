# ch24 概率统计直觉参考实现

## 1. 这是什么

`code/shiguang/foundation/ch24/` 是第 24 章的参考实现：用第 20/21/22 章的 56 条订单明细/44 个订单，演示随机变量、Bernoulli/二项分布、期望/方差、条件概率/贝叶斯、采样模拟与 L3 信息论直觉。

- `orders.csv` / `products.csv`：从 ch22 复制，同一份合成教学样本。
- `load.py`：清洗、去重、宽表、订单级/明细级计数、2×2、金额汇总。
- `probability.py`：Bernoulli/二项 PMF、正态密度、期望/方差/标准差、条件概率、贝叶斯。
- `sampling.py`：二项模拟、running proportion、seed。
- `information.py`：L3 熵/交叉熵/KL 的 Bernoulli 例子。
- `main.py`：CLI，`summary` / `distributions` / `expectation` / `bayes` / `sampling` / `info` / `figures` / `check`。
- `make_figures.py`：4 张图 × light/dark 的 PNG（`exports/`）与书内同名 SVG（`book/assets/images/ch24/`）。
- `practice.py`：8 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

数据登记在 `docs/case-shiguang.md` §6.3/§6.4/§6.6。

| 项 | 设定 |
|---|---|
| 原始明细 | 60 行；按 `(order_id, item_id)` 去重后 56 行 |
| 订单 | 44 个；订单状态完成 32 / 取消 6 / 退款 4 / 未知 2 |
| 明细状态 | 完成 44 / 取消 6 / 退款 4 / 未知 2 |
| 订单结构 | 44 = 32 + 12；56 = 44 + 12；12 个双明细订单都是已完成 |
| 金额行 | 39 = 44 − 5 行金额缺失；GMV 8,060 元 |
| 金额统计 | 均值 206.67；中位数 150；Q1 62.5；Q3 240；IQR 177.5 |
| 标准差 | 样本 233.45（ddof=1）；总体 230.44（ddof=0） |
| 2×2 | 数码完成 16 / 数码未完成 4 / 非数码完成 28 / 非数码未完成 8 |
| 未匹配 | `SP099` 2 行；非数码含未匹配；排除后 26/34=76.5% 只作对照 |
| 贝叶斯 | 1%/90%/5%、10,000 构造基数、后验 15.4%；10% 基础率 66.7%；构造示例 |

口径要点：

- **订单级 32/44 = 72.7% 是主线**。44 个订单含 2 个未知（清洗标签），未知按未完成计；这是本样本教学口径，不是平台完成率。
- **明细级 44/56 = 78.6% 只作对照**。44 = 32 + 12，56 = 44 + 12；12 个双明细订单都是已完成，所以明细级率更高。这是分析单位差异，不是“明细更容易完成”。
- **39 是金额统计的 n，不是第三个完成率**。39/56 = 69.6% 只能叫“成交额可用明细占比”；均值 206.67 是“元/行”。
- **56 条明细不是 56 个独立观测**。同一订单的多条明细共享状态；这是观测独立/伪重复问题，不是“事件独立”。
- **贝叶斯 1%/90%/5% 是构造示例**，不是拾光集市的审核比例/规则。
- `SP099` 的 150 元在 39 行金额内；不要与 §6.4 里未知状态的 150 混用。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `pandas`、`numpy`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch24` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch24
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py summary
python main.py distributions
python main.py expectation
python main.py bayes
python main.py sampling
python main.py info
python main.py figures
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py summary` 的关键输出：

```text
raw_rows=60 clean_rows=56 orders=44 products=8 amount_lines=39 gmv=8060
order_status={'已完成': 32, '已取消': 6, '退款中': 4, '未知': 2}
line_status={'已完成': 44, '已取消': 6, '退款中': 4, '未知': 2}
rates={'order_completed': 0.7273, 'line_completed': 0.7857}
order_structure={'orders': 44, 'completed_orders': 32, 'completed_lines': 44, 'double_line_orders': 12, 'double_line_completed': 12, 'extra_completed_lines': 12, 'lines': 56}
amount_line_share=0.6964
```

`python main.py expectation` 的关键输出（数值以本机为准）：

```text
amount_n=39 mean=206.67 median=150.0 std_sample=233.45 std_pop=230.44
amount_line_share=0.6964
```

`python main.py bayes` 的关键输出：

```text
2x2: digital_completed=16 digital_not=4 digital_total=20
     non_digital_completed=28 non_digital_not=8 non_digital_total=36
     total_completed=44 total_not=12 total=56
P(completed|digital)=0.8000 P(digital|completed)=0.3636
matched_non_digital_completed_rate=0.7647
bayes prior=0.01: flagged=585 true_positive=90 precision=0.1538
bayes prior=0.10: flagged=1350 true_positive=900 precision=0.6667
```

`python main.py sampling` 本机 1,000 批的关键结果：`min=22`、`max=40`、`running_proportion_last=0.7340`；mean/std 以实际输出为准。

`python main.py info` 的关键输出（L3）：

```text
entropy=0.7219
cross_entropy=1.0000
kl=0.2781
entropy_nats=0.5004
```

`python main.py figures` 会写出 8 个 PNG（`exports/`）和 8 个书内 SVG（`book/assets/images/ch24/`，目录存在时）。

## 6. 测试

```powershell
python -m pytest -q
```

测试覆盖：

- 60/56/44/8/39/8060、订单/明细状态、44=32+12、56=44+12、39=44−5、2×2 与 26/34。
- 金额均值/中位数/Q1/Q3/IQR、样本/总体标准差。
- Bernoulli/二项 PMF、骰子 E/Var、ddof、条件概率、贝叶斯、正态密度、非法输入。
- 同 seed 同结果、模拟范围/均值、running proportion。
- 熵/交叉熵/KL 数值、非负/不对称、非法分布。
- `tests/test_figures.py`：`tmp_path` 生成 8 个 PNG；书内 SVG 模式生成 16 个文件。
- `tests/test_practice.py` 默认 skip；填完一个 TODO 去掉对应 skip。

## 7. 边界与未验证

- 56 行订单/8 行商品是合成教学数据；不是平台真实订单/规模；不用于 P1 真实定价。
- 32/44 是样本教学口径；44 含 2 个未知，未知按未完成计；不是平台完成率。
- 56 条明细不是 56 个独立观测（12 个双明细订单共享状态）；39 是金额 n，不是完成率。
- 贝叶斯 1%/90%/5% 是构造示例；不是平台审核比例/规则。
- 本章不做抽样分布/标准误/置信区间/假设检验/p 值/显著性/卡方/A/B/因果；第 25 章才展开。
- Windows 优先；macOS/Linux/CI/中文字体未在本机逐一验证，报告里写「未验证」。
- 具体版本以 `requirements.txt` 为准；若安装失败，按错误信息调整到可用的 pandas/NumPy/matplotlib 版本，并记录实际版本。
