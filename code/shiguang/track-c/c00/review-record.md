# C0 review record

> 状态：**作者草稿已写；调度方已复跑（见 §5），第 1 轮修改见 §6，第 2 轮修改见 §7**。作者环境无执行权限（Bash 被沙箱拦截），§3 的“未验证”为作者初稿时的历史记录；以 §5–§7 及 `RUNS.md` 的实跑回填为准。新增改动（`figures_output_dir` 浅路径回退及其测试、`figures` 输出目录变化）待调度方实跑确认。

## 1. 意图

为方向 C 补数学：矩阵微积分、特征值/SVD 与条件数、优化基础、信息论与数值稳定。与基础册第 23/24/26 章的边界是“只讲差异”：不重讲向量/分布/导数定义的直觉，直接进入矩阵形式、梯度、条件数、凸性/约束/随机优化与数值稳定。

## 2. 交付物

- 正文：`book/track-c/00-math.qmd`（4 节 + 章末块；含 2 组浅/深 SVG、表 C0.1–C0.5）。
- 代码：`code/shiguang/track-c/c00/`（`matrix_calc.py`、`gradcheck.py`、`spectrum.py`、`optim_basics.py`、`info_numeric.py`、`main.py`、`make_figures.py`、`practice.py`、`tests/`、README/CHECKLIST/`review-record.md`）。
- 图片：`book/track-c/assets/images/c0/fig-c0-1-condition-{light,dark}.svg`、`fig-c0-2-logsumexp-{light,dark}.svg`。
- 预览：`book/track-c/_quarto.yml` 的 `chapters` 加入 `00-math.qmd`；不改主 `book/_quarto.yml`，不写 `published.txt`。
- 术语：`GLOSSARY.md` 补 13 条 C0 术语（雅可比、Hessian、VJP、特征值、奇异值、条件数矩阵版、低秩近似、凸集/凸函数、拉格朗日乘子、SGD、梯度噪声尺度、log-sum-exp/log-softmax、KL 方向、混合精度、梯度裁剪）。

## 3. 已验证 / 未验证

### 作者环境

- Bash 被拦截，未运行任何命令（无 stdout/exit code）。
- 手工核对（与代码断言一致）：
  - 线性层 `z=[-1.4,-2.3]`；softmax `[0.7109,0.2891]`；交叉熵 `0.3412`；`dL/dz=[-0.2891,0.2891]`；`dL/dx=[0.5781,0.5781]`。
  - `p=[0.9,0.05,0.05]`，`q=[0.2,0.4,0.4]`：`H(p)=0.3944`，`H(p,q)=1.5401`，`KL(p||q)=1.1457`，`KL(q||p)=1.3627`。
  - `log_sum_exp([1000,1001,1002])=1002.4076`（`ln 1.5032=0.4076`），`softmax=[0.0900,0.2447,0.6652]`。
  - 约束 `x+y=1.1` 时解为 `(0.55,0.55)`，`f=0.605`；LoRA `d=4096,k=1024,r=8` 比例 0.98%。
  - MSE `ŷ=-0.4`、`L=1.96`、`grad_w=[-2.8,-5.6]`、`grad_b=-2.8`。
  - `A=[[3,1],[1,3]]`：特征值 `[2,4]`、奇异值 `[4,2]`、`cond=2`、rank-1 相对误差 `0.4472`。
  - `H=diag(2,10)`：`cond=5`；κ=5 因子 `2/3`，降 10 倍 6 步；κ=50 因子 `49/51`，58 步。
  - 拉格朗日：`x=y=0.5`、`λ=-1`、`f=0.5`；LoRA 比例 `1/64=0.015625`。
  - `log_sum_exp([1000,1001,1002])=1002.4076`；稳定 softmax `[0.0900,0.2447,0.6652]`；KL `1.1457` / 反向 `1.3627`；`H(p,q)=1.5401`。
  - `y=3x+1, x~N(0,1), w=0`：全量梯度 −6、单样本方差 76、batch=16 标准差 √(76/16)≈2.1794。

### 未验证

- `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` 未运行。
- `python main.py figures` 未运行；书内 SVG 为手写，`figures` 输出到 `exports/`，需复跑对照（或替换书内图）。
- `quarto render book/track-c` 未运行。
- 全章 CJK 字数由 `grep -o '[一-龥]'` 手工统计：全文 8,555，章首 344，代码块 13，正文（去代码块、去章首）≈ 8,198；章末块 1,021。需 `bookpipe.py words` 回填确认。
- macOS/Linux/CI/中文字体未验证；float16/float32 精度演示只在 CPU 概念层，不是 GPU 实测。

## 4. 待主编复跑

请在 `code/shiguang/track-c/c00/` 跑：

```powershell
python main.py check
python main.py matrices
python main.py gradcheck
python main.py spectrum
python main.py constraints
python main.py sgd
python main.py softmax
python main.py kl
pytest
ruff check .
python -m compileall -q .
```

把实际输出回填到 §3 与 CHECKLIST。

## 5. 调度方复跑补记（2026-12-23）

- 已实跑 `main.py matrices/gradcheck/spectrum/constraints/sgd/softmax/kl/figures/check`：关键读数见 `RUNS.md`（`cross_entropy(y=0)=0.3412`、`gradcheck max_error=1.364e-11`、`cond(A)=2`、`cond(H)=5`、`KL(p||q)=1.1457`、`check ok`）。
- 工程门：`pytest` 13 passed、8 skipped；`ruff check` 通过（修正 1 处 import 排序）；`ruff format --check` 通过；`compileall` 退出码 0。`info_numeric.precision_demo()` 改为固定小数格式（`2048.0`/`100000000.0`），修正 NumPy 版本字符串差异；数值语义不变。
- 字数复核：全文 8570、去代码块 8557、章首 344、正文 8213 ≤ 8300。
- 仍待：`quarto render book/track-c`、书内 SVG 与 `exports/` 生成的 SVG 目检、macOS/Linux/CI；详见 `RUNS.md`。

## 6. 第 1 轮修改（2026-12-23，对应主编审核/试读意见）

- 正文：修正表 C0.2 标量→向量例子为 `f(t)=[t,2t]`、向量→标量形状为 n×1；二次型与 Hessian 差 2 倍的口径（统一 `½xᵀAx`，曲率=Hessian 特征值）；补正交矩阵、trace/det、正定/半正定、`AᵀA` 特征值开根定义奇异值；局部最小二阶条件改为“∇f=0 且 Hessian 正定（充分）/ 半正定（必要）”；补 SGD 模型 `ŷ=wx`、平方误差与标准正态矩的说明；补 `∂log-sum-exp/∂z_j=q_j` 与 `∂log_softmax/∂z_j=δ_{kj}−q_j` 的推导；L3 四条阅读路径补官方/出版页/arXiv/JMLR/DOI 链接；章首加前置（第 19/23/24/26 章，第 13/15 章惯例）；`§2.3`、`§4.2` 改为按小节标题引用，表 C0.1 加 H2 标题；等高线/路径表述与右图振荡因子（b：|1−αλ|=0.2；a：0.976）对齐；练习起点、练习 6/8、`precision_demo` 说明、正文取整数值与 `main.py matrices` 输出对齐。
- 图与配置：`main.py figures` 在仓库内写入 `book/track-c/assets/images/c0/`（离开仓库回退 `exports/`）；`make_figures.py` 标题与书内 SVG 对齐为“同在稳定区”；`book/track-c/_quarto.yml` 改双主题并挂 `theme/track-components.scss`（隐藏 `.only-dark`/`.only-light`），浅色图补 `{.only-light}`。
- 依赖：`requirements.txt` 按实跑环境回填 numpy 2.5.5 / matplotlib 3.11.2 / pytest 9.2.0 / ruff 0.17.1；CHECKLIST 的 `pip install -r requirements.txt` 改为待调度方在干净环境复跑。
- 待调度方实跑：`python main.py figures`（重新生成书内 4 个 SVG 并目检）、`pytest`/`ruff`/`compileall`、`quarto render book/track-c`（双主题与深浅图显隐）。

## 7. 第 2 轮修改（2026-12-23，对应主编审核/试读意见）

- 正文：Baydin 等自动微分综述链接改为已核实的 arXiv 链接（JMLR 18(153):1–43，2018，<https://arxiv.org/abs/1502.05767>），删除误指向 JMLR 18(205) 的 `17-416` 链接；`dL/dz` 全精度由 `∓0.28906` 改为 `∓0.28905`（§1 同步）；§2 特征值段改为按 `½xᵀAx` 口径“损失 `½Σλ_i y_i²`、λ_i 是曲率（二阶导）”；§3 sgd 输出说明分开“full_grad 是 2000 样本样本均值（理论 −6，样本约 −5.7468）”与“batch_std 与 theoretical_std 应接近”。
- 代码：`main.py` 新增 `figures_output_dir(root)`，先判 `len(root.parents) > 3` 再构造 `book_dir` 并检查存在性，否则回退 `root / "exports"`（复制到浅目录运行 `figures` 不再 IndexError）；`tests/test_c00.py` 新增浅路径回退与仓库结构两条测试（pytest 计数待调度方复跑更新）。
- 记录：`CHECKLIST.md` 的 `figures` 状态改为 `[ ]`（实现已改、书内 SVG 尚未由代码实跑生成）并合并原来重复的待跑项；`RUNS.md` 的 `figures` 行标注旧实跑为 `exports/` 输出、新行为待重跑回填；`review-record.md` 顶部状态改为与 §5–§7 一致。
- 待调度方实跑：`python main.py figures`（仓库内生成书内 4 个 SVG 并目检）、`pytest`/`ruff`/`compileall`、`quarto render book/track-c`；并把 `pytest` 实际 passed 数回填 `RUNS.md`/`CHECKLIST.md`。

## 8. 小修（2026-12-23，评审后意见）

- `tests/test_c00.py`：原 `test_figures_output_dir_falls_back_for_shallow_path` 用 `tmp_path/"c00"`，其父目录 >3 层，只测到“仓库外深层路径回退”；拆为 `test_figures_output_dir_falls_back_for_true_shallow_path`（`Path("practice")/"c00"`，`len(parents)<=3`，断言返回 `exports/`，覆盖不访问 `parents[3]` 的守卫）与 `test_figures_output_dir_falls_back_outside_repo_deep_path`（`tmp_path/"c00"`，父目录 >3 层但 `book_dir` 不存在，回退 `exports/`），保留 `test_figures_output_dir_uses_book_dir_in_repo_layout`。
- `CHECKLIST.md`、`RUNS.md`：`figures_output_dir` 测试数说明改为 3 条，待调度方复跑回填 passed 数。

## 9. 调度方最终复核（2026-12-23 19:30）

- 已复跑：`python main.py figures` 在仓库内写出 `book/track-c/assets/images/c0/` 4 个 SVG（light/dark 配色不同）；`python main.py check` → `check ok`；`pytest` → 16 passed、8 skipped；`ruff check` 通过；`ruff format --check` → 14 files already formatted；`compileall` 退出码 0。
- 正文 8300 字（按 `scripts/count_cjk.py`，≤8300）；`quarto render book/track-c` 由调度方在统一重建后复跑。
- 仍未验证：干净环境 `pip install -r requirements.txt`、macOS/Linux/CI、浏览器目检（浅/深图与 Mermaid）。
