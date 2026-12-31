# ch25 统计推断与实验基础参考实现

## 1. 这是什么

`code/shiguang/foundation/ch25/` 是第 25 章的参考实现：用第 24 章的 44 个订单/56 条明细，演示抽样分布与标准误、置信区间、假设检验与 p 值、效应量，以及卖家侧 A/B 教学模拟；L3 另给 bootstrap、置换检验、功效与偷看模拟。

- `orders.csv` / `products.csv`：从 ch24 复制，同一份合成教学样本。
- `load.py`：复用第 24 章清洗与计数口径，`assert_expected_counts` 写死 60/56/44/8/39/8060 与 2×2 16/4/28/8。
- `inference.py`：比例 SE、正态/Wilson 区间、两比例 z 检验、差异区间、相对提升、优势比、均值 t 区间、覆盖率模拟、scipy 交叉核对。
- `experiments.py`：A/B 随机分组、结局生成、汇总与决策；L3 的偷看/功效模拟。
- `resampling.py`：L3 bootstrap 与置换检验。
- `main.py`：CLI，`summary` / `ci` / `test` / `effect` / `ab` / `coverage` / `bootstrap` / `permutation` / `power` / `peeking` / `figures` / `check`。
- `make_figures.py`：5 张图 × light/dark 的 PNG（`exports/`）与书内同名 SVG（`book/assets/images/ch25/`）。
- `practice.py`：10 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

数据登记在 `docs/case-shiguang.md` §6.3/§6.4/§6.6/§6.7。

| 项 | 设定 |
|---|---|
| 原始明细 | 60 行；按 `(order_id, item_id)` 去重后 56 行 |
| 订单 | 44 个；完成 32 / 取消 6 / 退款 4 / 未知 2 |
| 明细状态 | 完成 44 / 取消 6 / 退款 4 / 未知 2 |
| 金额行 | 39 = 44 − 5 行金额缺失；GMV 8,060 元 |
| 金额统计 | 均值 206.67；中位数 150；样本标准差 233.45 |
| 2×2 | 数码完成 16 / 数码未完成 4 / 非数码完成 28 / 非数码未完成 8 |
| A/B 模拟 | 卖家侧 P1 定价预演；listing 级；4,000/组；`p_control=0.10`、`p_treatment=0.125`；seed=42；运行时生成，不落盘 |

口径要点：

- **32/44 = 72.7% 是订单级样本教学口径**，不是平台完成率。
- **56 条明细不是 56 个独立观测**：12 个双明细订单共享状态；2×2 的 p/CI 只作计算演示。
- **39 是金额统计的 n**，不是第三个完成率；39 行不是随机样本，金额右偏、含 4×840。
- **A/B 是构造模拟**：不是平台真实实验，不是 P1 上线；listing 级独立处理，不把“一卖家一 listing”写成平台事实。
- 主指标“7 天成交率”是教学设定：listing 发布起 7 个自然日内至少一笔“已完成”订单；不是 §3.1 的 7 天无理由退货。
- 1pp 是教学业务阈值，不是 P1 验收指标。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `pandas`、`numpy`、`matplotlib`、`scipy`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- `scipy` 版本见 `requirements.txt`（`1.16.0`）；安装后可用 `python -m pip freeze` 复核实际环境。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未逐一验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch25` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch25
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py summary
python main.py ci
python main.py test
python main.py effect
python main.py ab
python main.py coverage
python main.py bootstrap
python main.py permutation
python main.py power
python main.py peeking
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
two_by_two={'digital_completed': 16, 'digital_not': 4, 'digital_total': 20, 'non_digital_completed': 28, 'non_digital_not': 8, 'non_digital_total': 36, 'total_completed': 44, 'total_not': 12, 'total': 56, 'matched_non_digital_completed': 26, 'matched_non_digital_total': 34}
```

`python main.py ci` 的关键输出：

```text
proportion: n=44 x=32 p_hat=0.7273 se=0.0671 normal_ci=[0.5957, 0.8589] wilson_ci=[0.5815, 0.8365]
amount: n=39 mean=206.67 sd=233.45 se=37.38 df=38 t=2.0244 ci=[130.99, 282.34]
```

`python main.py test` 的关键输出：

```text
2x2: digital=16/20 non_digital=28/36 p_digital=0.8000 p_non_digital=0.7778
diff=0.0222 pooled=0.7857 pooled_se=0.1144 z=0.1942 p_value=0.8460
risk_difference_ci=[-0.1995, 0.2440] (unpooled se=0.1131)
crosscheck: chi2=0.0377 chi2_p=0.8460 min_expected=4.29 fisher_p=<以实际输出为准>
warning=observations_not_independent: 56 lines from 44 orders; 12 double-line orders share status. p/CI are calculation demos, not a valid conclusion.
```

`python main.py effect` 的关键输出：

```text
absolute_diff=0.0222 relative_lift=0.0286 odds_ratio=1.1429
risk_difference_ci=[-0.1995, 0.2440]
interpretation: 2.2pp absolute / 2.9% relative; interval is very wide
```

`python main.py ab` 的字段：

```text
design: n_per_arm=4000 p_control=0.100 p_treatment=0.125 seed=42 threshold=0.01
observed: control=391/4000=0.0978 treatment=488/4000=0.1220
diff=0.0242 relative_lift=0.2481 odds_ratio=1.2826 pooled_se=0.0070 z=3.4678 p_value=0.0005 ci=[0.0106, 0.0379]
decision=ship_pending_guardrail: 统计门槛通过，待护栏确认
guardrail=not_simulated: 最终上线需人工确认退款率未变差
note=constructed simulation; not platform data; not P1 launch
```

`diff=0.0242` 即 2.42pp；正文/图统一写 2.42pp。本次复跑（seed=42）的 `decision` 是 `ship_pending_guardrail`：统计门槛通过，但本章没有模拟退款率，所以不能直接写“上线”。若 CI 下界未过 1pp，按 `decision` 的提示写“统计显著但未过阈值/继续实验”；若护栏确认变差，写“不上线”。不要换 seed 凑结果。

`python main.py coverage` 的字段：

```text
coverage: assumed_p=0.7273 n=44 trials=1000 cover_count=916 coverage=0.9160 confidence=0.95
exact_coverage: normal=0.9248 wilson=0.9395 (nominal confidence is not the same as actual coverage)
note=assumed p is the teaching truth; real projects do not know it
```

名义 95% 的正态区间在这个 n/p 下实际覆盖率约 92.48%，1,000 次模拟为 91.6%；Wilson 约 93.95%。不要把假定 p 当平台真实值。

`python main.py bootstrap` / `permutation` 的字段：

```text
bootstrap_mean: n=39 observed=206.67 resamples=10000 ci=[140.89, 284.23]
t_ci: mean=206.67 ci=[130.99, 282.34]
permutation: observed_diff=0.0242 resamples=2000 p_value=0.0010
z_test: p_value=0.0005
```

bootstrap 与 t 区间宽度接近，但位置不同：bootstrap 下界更高，t 区间更靠左。`python main.py power` / `peeking` 是 L3 演示；本机复跑 2.5pp 功效 0.950、1pp 功效 0.795，偷看假阳性率 0.1400；数值随模拟次数/seed 变化，只读趋势。

`python main.py figures` 会写出 10 个 PNG（`exports/`）和 10 个书内 SVG（`book/assets/images/ch25/`，目录存在时）。

## 6. 测试

```powershell
python -m pytest -q
```

测试覆盖：

- 60/56/44/8/39/8060、订单/明细状态、44=32+12、56=44+12、39=44−5、2×2 与 26/34。
- 金额均值/中位数/Q1/Q3/IQR、样本/总体标准差。
- 比例 SE、正态/Wilson 区间、两比例 z、差异 CI、相对提升、优势比、均值 t 区间、覆盖率模拟与精确覆盖率。
- scipy 交叉核对：单比例精确检验、单均值 t、2×2 卡方/Fisher。
- A/B 分组等量、同 seed 复现、固定表汇总、护栏决策标签、偷看/功效小规模模拟。
- bootstrap/置换检验、同 seed 复现、非法输入。
- `tests/test_figures.py`：`tmp_path` 生成 10 个 PNG；书内 SVG 模式生成 20 个文件。
- `tests/test_practice.py` 默认 skip，共 10 个 TODO；填完一个去掉对应 skip。

## 7. 边界与未验证

- 56 行订单/8 行商品是合成教学数据；不是平台真实订单/规模；不用于 P1 真实定价。
- 32/44 是样本教学口径；44 含 2 个未知，未知按未完成计；不是平台完成率。
- 56 条明细不是 56 个独立观测（12 个双明细订单共享状态）；2×2 的 p/CI 只作计算演示。
- 39 是金额 n，不是完成率；39 行不是随机样本，金额右偏、含 4×840。
- A/B 是构造模拟；不是平台真实实验，不是 P1 上线；listing 级独立处理，不写“一卖家一 listing”为平台事实。
- 主指标“7 天成交率”/1pp 阈值是教学设定；护栏“退款率”只在设计单里出现，本章不模拟。
- 本章不做模型评估指标/交叉验证/过拟合（第 27/29 章）、不做 DID/uplift/正式实验设计（方向 B 第 9 章）。
- 书内 5 图有 light/dark 两版；`python main.py figures` 会按代码重画并覆盖同名 SVG。
- Windows 优先；macOS/Linux/CI/中文字体未逐一验证。
