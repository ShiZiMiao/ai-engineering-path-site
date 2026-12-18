# 第 1 章：从感知机到神经网络

本目录是《AI 工程之路》基础·下第四部第 1 章的示例代码。它用纯 NumPy 写一个
2 输入 - 2 隐藏 - 1 输出的两层网络，在 XOR 四点上演示前向、BCE、反向传播、
梯度下降与梯度检查；不引入 PyTorch（第 2 章才换框架）。

## 文件

- `data.py`：XOR 四点；NumPy 生成两月牙（选做），seed 固定；
- `nn_numpy.py`：`sigmoid`、`init_params`、`hand_params`、`forward`、`bce_loss`、
  `backward`、`update`、`train`、`predict`、`numeric_grad`、`grad_check`；
- `main.py`：命令行入口（`train`、`predict`、`grad_check`）；
- `make_figures.py`：4 组 light/dark SVG，写到 `book/assets/images/chl01/`；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：数据、前向、反向/梯度检查、训练、数值稳定；练习默认 skip；
- `DATA_NOTES.md`：数据口径、seed、生成方式；
- `CHECKLIST.md`、`review-record.md`：工程门与审查记录。

## 数据口径

- XOR：`(0,0)->0`、`(0,1)->1`、`(1,0)->1`、`(1,1)->0`，4 行 × 2 列；
- 两月牙：300 个点，两类各 150，`seed=411`，噪声 0.10；运行时生成，不落盘；
- 两者都是数学玩具，不是拾光集市平台数据，不含个人信息；不写进案例圣经；
- §1 的“挂牌价 + 卖家评分”场景是构造示例，只用案例圣经登记过的定性事实，
  不是平台真实规则。

## 运行（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py train
python main.py predict --x 0 1
python main.py grad_check
```

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py train
```

## 命令与预期

### `python main.py train`

默认 `xor`、`hidden=2`、`seed=7`、`lr=0.5`、`epochs=10000`、随机初始化。

```text
data: xor  n=4  hidden=2  init=random  seed=7  lr=0.5
loss: 0.7462 -> 0.0022
x1 x2  y  p(y=1)  pred
0.0 0.0  0  ~0.01  0
0.0 1.0  1  ~0.99  1
1.0 0.0  1  ~0.99  1
1.0 1.0  0  ~0.01  0
accuracy: 100.00% (4/4)
PASS: loss < 0.01, accuracy 4/4
```

- 初始 loss 是 0.7462；四点概率约 0.33/0.38/0.31/0.37，不都接近 0.5；
- 训练成功时应 <0.01，且四点全对；`p(y=1)` 列给的是四舍五入后的量级；
- 具体末位随 seed/机器变化；XOR 只有 4 个点，随机初始化也可能停在 2/4，
  换 `--seed 1` 再跑，排查顺序见正文 §7 和 第 4 章；
- 以上 loss 与初始概率是 seed=7 的复跑读数；p 列末位以实跑为准。

### `python main.py predict --x 0 1`

用 §4 的手工权重（OR/NAND→AND 放大 4 倍）做单点前向，和正文手算逐项对照：

```text
x = (0.0, 1.0)
z1 = [2. 2.]
a1 = [0.88079708 0.88079708]
z2 = [1.04637662]
a2 = [0.7401]
p(y=1) = 0.7401
```

`a2` 的打印末位随 NumPy 版本；正文按 0.7401 讲，`p(y=1)` 的 0.7401 是四舍五入。

### `python main.py grad_check`

默认单点 `x=(0,1), y=1`，与 §5 手算一致；`--all` 用四个点取平均。

```text
grad_check: single point x=(0,1), y=1
W1: max relative error = 6.01e-11
b1: max relative error = 6.01e-11
W2: max relative error = 7.76e-13
b2: max relative error = 9.48e-12
PASS: all < 1e-6 (worst 6.01e-11)
```

以上为主编复跑读数；不同环境的末位可能不同，判据是 `< 1e-6`。

### 失败对照

```powershell
python main.py train --init zero    # loss 0.6931 不动，2/4，FAIL，退出码 1
python main.py train --lr 10        # loss 震荡/停在高位，FAIL，退出码 1
python main.py train --data moons --hidden 8 --epochs 5000   # 选做
```

全零初始化的读数是确定的：两个隐藏单元完全一样，网络退化成常数输出，
XOR 最优常数预测是 0.5，BCE=0.6931，四点对两个，accuracy 50%。

## 工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
python -m pytest -q
python main.py train
python main.py grad_check
python make_figures.py
```

`pytest` 默认会跳过 `tests/test_practice.py` 里的 6 个练习测试；做完一个
`practice.py` 的 TODO，就去掉对应测试的 skip 再跑。`train`/`grad_check`
失败时以退出码 1 结束，CI 能据退出码拦截。

## 官方文档

- NumPy：<https://numpy.org/doc/stable/>
- matplotlib：<https://matplotlib.org/stable/>
- pytest：<https://docs.pytest.org/>

写作时的主流做法是“NumPy 手写 + matplotlib + pytest”；请查最新文档确认版本。

## 图

`python make_figures.py` 会写 4 组 light/dark SVG：

- `fig-01-1-xor`：XOR 四点与两条失败直线；
- `fig-01-2-hidden-space`：原空间 vs 隐藏空间；
- `fig-01-3-backprop`：计算图与前向/反向数值；
- `fig-01-4-training`：loss 曲线与决策边界演化。

仓库里的 SVG 是按同一口径手绘的示意版；复跑脚本会用 matplotlib 覆盖。
