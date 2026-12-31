# C0 运行记录

> 2026-12-23 调度方本机实跑（Windows，`.venv` Python 3.12 + NumPy，CPU-only；无 PyTorch/GPU/联网）。float16/float32 仅为 NumPy 概念演示，不是 GPU 实测。

## 已跑命令与结果（在 `code/shiguang/track-c/c00/`）

| 命令 | 结果 |
|---|---|
| `python main.py matrices` | `cross_entropy(y=0)=0.3412`、`dL/dz=[-0.2891,0.2891]`、`dL/dx=[0.5781,0.5781]`、`dL/db=[-0.2891,0.2891]`；`MSE: y_hat=-0.4 resid=-1.4 loss=1.96`、`grad_w=[-2.8,-5.6] grad_b=-2.80` |
| `python main.py gradcheck` | `max_error=1.364e-11`（linear+CE）、`max_error=1.940e-11`（MSE），`h=1e-05` |
| `python main.py spectrum` | `singular_values=[4.0,2.0]`、`cond(A)=2.0000`、`rank1 fro_rel=0.4472`、`Hessian eig=[2.0,10.0]`、`Hessian cond=5.0000`、`kappa=5 steps_to_10x=6`、`kappa=50 steps_to_10x=58`、`lora d=1024 k=1024 r=8 ratio=0.015625` |
| `python main.py constraints` | 凸性判据 `True/True/False/False/True` 与 5 条断言一致；拉格朗日解 `{'x':0.5,'y':0.5,'lam':-1.0,'f':0.5}` |
| `python main.py sgd` | `full_grad=-5.7468`；`batch=16: mean=-5.9515 std=2.2454 theoretical=2.1794` |
| `python main.py softmax` | 朴素 `[nan nan nan]`；稳定 `[0.09,0.2447,0.6652]`；`log_sum_exp=1002.4076`；`log_softmax=[-2.4076,-1.4076,-0.4076]`；`cross_entropy(y=2)=0.4076`；`precision={'float16_exp12':'inf','float32_exp100':'inf','float16_2048_add_1':'2048.0','float32_1e8_add_1':'100000000.0'}` |
| `python main.py kl` | `H(p)=0.3944`、`H(p,q)=1.5401`、`KL(p||q)=1.1457`、`KL(q||p)=1.3627`、`KL grad at z=log(q)=[-0.7,0.35,0.35]` |
| `python main.py figures` | 调度方 2026-12-23 19:30 实跑：仓库内写入 `book/track-c/assets/images/c0/fig-c0-1-condition-{light,dark}.svg`、`fig-c0-2-logsumexp-{light,dark}.svg`（4 个 SVG；浅/深配色不同，已核对文件差异） |
| `python main.py check` | `check ok` |
| `pytest -q` | 2026-12-23 19:30 调度方复跑 `16 passed, 8 skipped`（练习默认 skip；`figures_output_dir` 3 条测试包含浅路径回退、仓库外深层路径回退、仓库结构写书内目录） |
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `14 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |

## 修复记录（调度方）

- `info_numeric.py` 的 `precision_demo()` 把 float16/float32 结果改为固定小数格式（`2048.0` / `100000000.0`），避免 NumPy 版本间 `2.048e+03` 字符串差异；数值语义不变，`f"{float(x):.1f}"` 只改展示。
- `pytest` 复跑通过；`ruff check --fix` 只调整 import 排序，`ruff format` 调整 3 个文件格式。

## 环境版本（2026-12-23 调度方实跑环境，已回填 requirements.txt）

- numpy 2.5.5、matplotlib 3.11.2、pytest 9.2.0、ruff 0.17.1（仓库 `.venv`，Python 3.12）。
- 干净环境 `python -m pip install -r requirements.txt`：待调度方复跑确认；`precision_demo()` 输出格式已固定，不受 NumPy 版本打印差异影响。

## 字数与未验证

- 第 1 轮修改后字数待调度方用 `scripts/count_cjk.py book/track-c/00-math.qmd` 复跑回填（作者环境用 grep 统计：全文约 8,718，章首 420，代码块 13，正文约 8,285 ≤ 8,300）。
- 书内图 `book/track-c/assets/images/c0/*.svg` 已由 `python main.py figures` 在仓库内重新生成（4 个，浅/深配色不同）；浏览器目检未做。
- `quarto render book/track-c`（双主题与 `.only-light`/`.only-dark` 显隐）、macOS/Linux/CI 未验证。
- CPU/NumPy 教学演示，不是 GPU 训练或生产数值结论。
