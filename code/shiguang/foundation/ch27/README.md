# ch27 机器学习是什么参考实现

## 1. 这是什么

`code/shiguang/foundation/ch27/` 是第 27 章的参考实现：用一份合成的同型号键盘历史挂牌/成交样本，演示样本/特征/标签、训练/验证/测试划分、不同复杂度模型的 train/val 损失与过拟合。

- `data.py`：`make_listings(n=120, seed=42)` 生成 `listing_id` / `listed_price` / `sold_price`。
- `split.py`：`split_indices` 按 60/20/20 返回互不重叠的索引；余数归训练集。
- `fit.py`：min-max（只用训练集拟合）、多项式特征矩阵、`lstsq` 拟合、预测、MSE。
- `main.py`：CLI，`table` / `split` / `fit` / `overfit` / `figures` / `check`。
- `make_figures.py`：图 27.3 两联图（light/dark）；PNG 进 `exports/`，SVG 进 `book/assets/images/ch27/`。
- `practice.py`：6 个 TODO + 2 个 L3 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

| 项 | 设定 |
|---|---|
| 名称 | 第 27 章机器学习教学样本（同型号键盘历史挂牌/成交） |
| 来源 | `data.py` 运行时用 NumPy `default_rng(42)` 生成，不落盘 |
| 规模 | 120 条；`listing_id` 为 `K0001`–`K0120` |
| 字段 | `listing_id`、`listed_price`（整数 180–420）、`sold_price`（整数） |
| 生成顺序 | 先抽 120 个 `listed_price`，再抽 120 个 `N(0,12)` 噪声；`sold_price = clip(round(0.85 × listed_price + noise), 30, 500)` |
| 依赖版本 | 以 `requirements.txt` 为准；README 记录 NumPy 版本与 seed |

口径要点：

- 合成教学样本，不是平台真实成交/规模；只含已成交样本，不代表成交率。
- 120 条同型号是教学构造，不是平台挂牌规模；`K` 前缀与案例圣经 §6.7 的 `listing_id` 不互通。
- 不写入 `products.csv` / `orders.csv`，不改 §6.1 五字段；`sold_price` 不是 §6.3 的 `unit_price`。
- 0.85 非平台规则，不复现 260/280 这一条，不用于 P1。
- 缩放参数只在训练集上拟合；验证/测试集只变换。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `numpy`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未逐一验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch27` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch27
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py table
python main.py split
python main.py split --seed 7
python main.py fit
python main.py overfit
python main.py overfit --seed 7
python main.py figures
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py table` 的关键输出（前 5 行数值以实际运行为准）：

```text
n=120
X shape=(120, 1)  y shape=(120,)
listing_id  listed_price  sold_price
K0001       ...           ...
...
note=synthetic teaching sample; not platform transactions or scale
```

`python main.py split` 的关键输出：

```text
n=120 train=72 val=24 test=24 disjoint=True seed=42
note=60/20/20 hold-out; the remainder goes to the training set
```

`python main.py split --seed 7` 只改变划分，仍输出 72/24/24；`seed=` 会变成 7。

`python main.py fit` 的关键输出（主编复跑，Python 3.12.10 / NumPy 2.5.5）：

```text
degree=1 n_features=2
train_loss(MSE)=130.01 val_loss(MSE)=72.19
note=listed_price is scaled with train-only min-max before fitting
```

`python main.py overfit` 的关键输出（1/3/9 为主编复跑数值；21 次以本机复跑为准）：

```text
degree  n_features  train_loss(MSE)  val_loss(MSE)
     0           1          约 3.6e3           约 3.6e3
     1           2           130.01              72.19
     3           4           128.50              71.18
     9          10           111.12              71.41
    21          22           更低                明显更高
chosen_degree=3
test_loss(MSE)≈132 (reported once)
note=choose on val; touch test only once; seed=42
```

`chosen_degree` 在本数据上通常是 3；degree 9 的训练损失更低，但验证损失没有明显变差——它还不算过拟合。degree 21 才是本章的过拟合教具：训练损失更低、验证损失明显反弹。关键是趋势：degree 0 双高，degree 1/3 双低，degree 21 train 更低、val 明显更高。具体数值随 NumPy 版本和划分略有差异。

`python main.py check` 通过时输出 `check: ok`；若抛出 `RuntimeError: degree 21 should generalize worse`，说明当前 seed 下 21 次没有过拟合，先检查 21 次的 val 是否高于 1 次，不要改断言凑通过。

`python main.py figures` 会在 `exports/` 写 2 个 PNG；若 `book/assets/images/ch27/` 存在，再写 2 个 SVG。

## 6. 测试

```powershell
python -m pytest -q
```

预期：18 passed、8 skipped（`tests/test_practice.py` 默认 skip）。测试覆盖：

- 教学表形状、编号范围、价格范围、seed 可复现、不同 seed 变化、非法 n。
- 60/20/20 划分、余数归训练集、seed 可复现、不同 seed 变化、非法比例。
- MSE、特征矩阵列数与首列、完美直线拟合、min-max 拟合/变换、非法形状。
- 图 27.3 两联图能构建、能写 PNG、未知主题报错。
- `main.py check` 的不变量（含 degree 21 的过拟合断言）。
- `tests/test_practice.py` 默认 skip；填完一个 TODO 去掉对应 skip。

## 7. 边界与未验证

- 合成教学样本；不是平台真实成交/规模；0.85 非平台规则；不复现 260/280；不用于 P1。
- 本章不教特征工程、数据泄漏、指标、交叉验证、线性/逻辑回归从零；这些分别在第 28/29/30 章。
- 本章只用 MSE 作损失读数，不计算/不命名 RMSE、MAE、Accuracy、P/R/F1。
- 本章不引入 `polyfit` 或 sklearn；拟合只用 `np.column_stack` + `np.linalg.lstsq`，不推导最小二乘。
- Windows 优先；macOS/Linux/CI/中文字体未在本机逐一验证，报告里写“未验证”。
- 具体版本以 `requirements.txt` 为准；若安装失败，按错误信息调整到可用的 NumPy/matplotlib 版本，并记录实际版本。
