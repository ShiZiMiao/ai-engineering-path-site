# ch26 导数与梯度下降参考实现

## 1. 这是什么

`code/shiguang/foundation/ch26/` 是第 26 章的参考实现：用一维二次函数、3 个构造点与二维玩具函数，演示导数/偏导数/梯度、链式法则、一维/二维全量梯度下降、学习率与停止条件。

- `losses.py`：一维二次 `(k−3)²`、单参数 MSE（预测 `ŷ=kx`）、二维二次 `(a−1)²+5(b−2)²`，以及解析梯度。
- `derivatives.py`：中心差分数值导数/梯度、最大绝对误差、梯度检查。
- `descent.py`：一维/二维全量梯度下降；返回参数/损失历史、`converged` 与 `stop_reason`。
- `pricing.py`：260/280 单点教学损失（原始 + 除以 260² 的缩放版）。
- `main.py`：CLI，`pricing` / `derivative` / `chain` / `descent` / `lr` / `contour` / `gradcheck` / `figures` / `check`。
- `make_figures.py`：4 张核心图 + 1 张可选 L3 图 × light/dark 的 PNG（`exports/`）；书内 `book/assets/images/ch26/` 目前只有 4 张核心图的 8 个 SVG，L3 图不写入书内。
- `practice.py`：8 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

| 项 | 设定 |
|---|---|
| 案例事实 | 机械键盘原价 699、卖家最初挂牌 300、同款历史成交 260、近似款 200、运营建议 260–280、卖家最终挂 280（`docs/case-shiguang.md` §5.1） |
| §1 基准 | 历史成交 260 |
| §1 教学目标 | 卖家最终挂牌 280；它是运营建议之后的价格，不是最初 300，不是成交价 |
| §1 定价系数 | `k = 参考价 / 260`；k=1 为 260，k≈1.0769 为 280；不是折扣系数 |
| §1 加价幅度 | `(280−260)/260≈7.69%`；相对 260 的加价幅度，不是利润率 |
| §1 损失 | `L_raw=(260k−280)²`；缩放版 `L=(k−280/260)²`；教学构造，不是 P1 模型/平台规则 |
| §3 构造点 | `x=[1,2,3]`、`y=[2.2,3.8,6.1]`；3 个构造教学点，不是订单/商品数据 |
| §5 玩具函数 | `L(a,b)=(a−1)²+5(b−2)²`；二维玩具函数，不是真实模型 |

口径要点：

- §1 的单点损失最优解是“让参考价等于 280”，只演示方向与尺度，不证明定价策略。
- 本章不新增数据集、不读 `orders.csv`/`products.csv`、不做数据卡、不写订单/商品价格数据表。
- §1 的 `k` 是参考价倍数；§3 的 `k` 是预测系数 `ŷ=kx`；两者含义不同，不要混用数值。
- 本章只做全量梯度下降；小批量 SGD、momentum、Adam 只在正文 §6 点名，第 41 章系统讲。
- 本章不出现矩阵梯度；最多一句“第 30 章讲矩阵形式”。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `numpy`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未逐一验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch26` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch26
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py pricing
python main.py derivative
python main.py chain
python main.py descent
python main.py lr
python main.py contour
python main.py gradcheck
python main.py figures
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py pricing` 的关键输出：

```text
design: base=260.00 target=280.00 k*=1.076923 markup=7.69%
k      L_raw       dL_raw/dk    L_scaled    dL_scaled/dk  direction
0.9500  1089.0000  -17160.0000   0.016109      -0.253846  increase k
1.0000   400.0000  -10400.0000   0.005917      -0.153846  increase k
1.0500    49.0000   -3640.0000   0.000725      -0.053846  increase k
1.0769     0.0000       0.0000   0.000000       0.000000  at minimum
1.1000    36.0000    3120.0000   0.000533       0.046154  decrease k
```

`python main.py derivative` 的关键输出：

```text
f(k) = (k - 3)^2
f'(1.0) analytic=-4.000000 numerical=-4.000000
f'(3.0) analytic=0.000000 numerical=0.000000
f'(5.0) analytic=4.000000 numerical=4.000000
```

数值导数的误差在浮点量级（约 1e-11），显示为 0.000000 是正常的；用 `gradcheck` 可以看到具体误差。

`python main.py chain` 的关键输出：

```text
L(1)=4.763333 grad(1)=-9.400000 optimal_k=2.007143
numeric_grad(1)=-9.400000
```

`python main.py descent` 的关键输出（浮点末位、迭代次数以实际复跑为准）：

```text
alpha=0.01: params=(2.602141) loss=0.158292 iterations=100 converged=False stop=max_iter
alpha=0.10: params=(3.000000) loss≈2e-17 iterations=91 converged=True stop=gradient
alpha=1.10: params=(...) loss=7.6e+11 iterations≈70 converged=False stop=diverged
alpha=0.10 (pricing): params=(1.076923) loss≈0 iterations≈75 converged=True stop=gradient
```

`python main.py lr` 的字段：每个学习率的最终 k、最终损失、迭代次数、是否收敛、停止原因。参考值：

```text
alpha=0.01  final_k≈2.602141  final_loss≈1.583e-01  未收敛  max_iter
alpha=0.10  final_k≈3.000000  final_loss≈5.8e-19   收敛    gradient
alpha=1.10  final_k≈...       final_loss≈7.6e+11   未收敛  diverged
```

`python main.py contour` 的关键输出：

```text
gradient at start = [-4.0000, -30.0000]
result: params=(1.000000, 2.000000) loss≈2e-17 iterations=188 converged=True stop=gradient
```

`python main.py gradcheck` 的关键输出：

```text
1D: analytic=-4.000000 numerical=-4.000000 error≈0
2D: analytic=[-4. -30.] numerical=[-4. -30.] error≈0
MSE: analytic=-9.400000 numerical=-9.400000 error≈0 ok=True
```

`python main.py check` 通过时输出 `check: ok`。

## 6. 测试

```powershell
python -m pytest -q
```

预期：21 passed、8 skipped（`tests/test_practice.py` 默认 skip）。测试覆盖：

- 一维二次/MSE/二维二次的损失与解析梯度；非法形状、空输入、非正曲率。
- 中心导数/梯度与解析值对照；`check_gradient` 的 True/False 与负容差报错。
- 一维 GD 收敛/慢/发散；二维 GD 收敛；非法学习率、负 max_iter、错误形状。
- 定价原始/缩放损失、梯度、最优点、加价幅度。
- `tests/test_figures.py`：`tmp_path` 生成 10 PNG + 8 SVG，断言存在且非空；另检查 `ᵢ`/`∇` 缺字与对应字体警告。
- `tests/test_practice.py` 默认 skip；填完一个 TODO 去掉对应 skip。

## 7. 边界与未验证

- 260/280 是案例事实；280 是卖家最终挂牌价，不是成交价；7.69% 是相对 260 的加价幅度，不是利润率；损失是教学构造，不是 P1 模型/平台规则。
- 3 个 (x,y) 是构造教学点，不是订单/商品数据；二维函数是玩具函数。
- 本章不做线性/逻辑回归训练（第 30 章）、不做 P1 定价模型（第 34–36 章）、不实现反向传播框架（第 37 章）、不做优化器全谱（第 41 章）、不提前讲矩阵梯度（第 30 章）。
- 梯度下降可能停在不同局部最小，也可能不收敛或停在鞍点；不保证是局部最小/全局最优。损失下降 ≠ 模型变好；本章不做评估/过拟合（第 27/29 章）。
- Windows 优先；macOS/Linux/CI/中文字体未在本机逐一验证，报告里写“未验证”。
- 具体版本以 `requirements.txt` 为准；若安装失败，按错误信息调整到可用的 NumPy/matplotlib 版本，并记录实际版本。
