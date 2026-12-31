# C0 数学补强参考实现

## 1. 这是什么

`code/shiguang/track-c/c00/` 是方向 C 第 0 章（C0）《数学补强》的参考实现：用 2×2/3 类小例子，把基础册第 23/24/26 章的直觉升级为矩阵形式、梯度、条件数与数值稳定实现。

- `matrix_calc.py`：线性层 `z=Wx+b` 的前向/反向、2 类 softmax+交叉熵、单参数 MSE 的解析梯度；第 26 章二维玩具函数。
- `gradcheck.py`：中心差分数值梯度与解析梯度对照（`h=1e-5`）。
- `spectrum.py`：2×2 对称矩阵特征值、奇异值、条件数、低秩近似误差、LoRA 参数量比例、二次函数收敛因子。
- `optim_basics.py`：凸性二阶判据、等式约束拉格朗日小例子、小批量梯度方差（seed 固定）。
- `info_numeric.py`：log-sum-exp、朴素/稳定 softmax、log-softmax、交叉熵、KL、KL 对 logits 的梯度、float16/float32 精度演示。
- `main.py`：CLI：`matrices` / `gradcheck` / `spectrum` / `constraints` / `sgd` / `softmax` / `kl` / `figures` / `check`。
- `make_figures.py`：2 组浅/深 SVG（条件数等高线、log-sum-exp 数值对比）；在仓库内运行 `main.py figures` 写入 `book/track-c/assets/images/c0/`，离开仓库时写入 `exports/`。
- `practice.py`：8 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只用 NumPy + matplotlib；不引入 PyTorch、SciPy、自动微分框架；不联网、不需要 API key、不需要 GPU。

## 2. 数据与口径

| 项 | 设定 |
|---|---|
| §1 线性层 | `W=[[1,2],[3,4]]`，`x=[0.5,-1]`，`b=[0.1,0.2]` → `z=[-1.4,-2.3]`；构造示例 |
| §1 交叉熵 | 2 类，标签 y=0，`L≈0.3412`；`dL/dz = softmax(z) − one_hot` |
| §1 MSE | `w=[0.5,-0.5]`，`x=[1,2]`，`b=0.1`，`y=1` → `ŷ=−0.4`，`L=1.96`，`∇w=[−2.8,−5.6]`，`∂L/∂b=−2.8` |
| §2 谱 | `A=[[3,1],[1,3]]`：特征值 2、4；奇异值 4、2；`cond=2`；rank-1 Frobenius 相对误差 0.4472 |
| §2 条件数 | 第 26 章 Hessian `diag(2,10)`：`cond=5`；κ=5 收敛因子 2/3，降 10 倍约 6 步；κ=50 因子 49/51，约 58 步 |
| §2 LoRA | `d=k=1024, r=8`：`r(d+k)/(dk)=1/64=0.015625`；只是参数量算术，不是 LoRA 实现 |
| §3 约束 | `min x²+y² s.t. x+y=1` → `x=y=0.5`，`λ=−1`，`f=0.5` |
| §3 小批量 | `y=3x+1`，`x~N(0,1)`，`w=0`：全量梯度 −6，单样本方差 76，batch=16 标准差 `√(76/16)≈2.1794` |
| §4 KL | `p=[0.9,0.05,0.05]`，`q=[0.2,0.4,0.4]`：`H(p)≈0.3944`，`H(p,q)≈1.5401`，`KL(p||q)≈1.1457`，`KL(q||p)≈1.3627` |
| §4 稳定实现 | `z=[1000,1001,1002]`：朴素 `exp` 溢出；稳定 softmax `[0.0900,0.2447,0.6652]`；`LSE≈1002.4076` |
| §4 精度演示 | float16 `exp(12)=inf`、`2048+1=2048`；float32 `exp(100)=inf`、`1e8+1=1e8`；CPU 教学演示，不是 GPU 实测 |

口径要点：

- 所有矩阵、logits、函数都是构造教学例子，不读业务 CSV，不新增数据集/数据卡。
- 不写模型名/版本、不写 benchmark；float16/float32 演示只说明“精度有限会溢出/吞小数”，不宣称训练或生产结论。
- 第 26 章的二维玩具函数 `L=(a−1)²+5(b−2)²` 沿用，不重讲导数定义。

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。依赖版本按 2026-12-23 实跑环境锁定（requirements.txt：numpy 2.5.5 / matplotlib 3.11.2 / pytest 9.2.0 / ruff 0.17.1）；干净环境安装待调度方复跑确认。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `numpy`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未逐一验证。

## 4. 安装

先把仓库里的 `code/shiguang/track-c/c00` 整个目录复制到自己的练习目录。下面 `<练习目录>` 换成复制目标的父目录。

```powershell
cd <练习目录>\c00
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 5. 运行

```powershell
python main.py matrices
python main.py gradcheck
python main.py spectrum
python main.py constraints
python main.py sgd
python main.py softmax
python main.py kl
python main.py figures
python main.py check
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

预期输出（`main.py check` 只打印一行 `check ok`；上面各命令的关键行见正文 §1–§4）：

```text
check ok
```

`figures` 在仓库内运行时写入 `book/track-c/assets/images/c0/`（同名浅/深 4 个 SVG，供书稿引用）；离开仓库运行时写入 `exports/`（不进 Git）。

## 6. 练习

`practice.py` 有 8 个 TODO：交叉熵+梯度、2×2 特征值、条件数、凸性判据、小批量梯度标准差、稳定 softmax、KL、LoRA 参数比例。`tests/test_practice.py` 通过 `_check(fn)` 捕获 `NotImplementedError` 自动 `pytest.skip`；填完一个函数直接跑 `pytest`，对应测试会从 `s` 变成 `.`，不需要删任何装饰器。

## 7. 边界

- 不实现反向传播框架（第 37 章）、不实现优化器（第 41 章）、不写 PEFT/LoRA 代码（第 48 章/C10）、不写分布式训练代码（C7/C11）、不写推理引擎代码（C12）。
- 没有“学完就能就业”的承诺；本章只打数学底。
- macOS/Linux/CI 未验证；float16/float32 精度演示为 CPU 教学演示。
