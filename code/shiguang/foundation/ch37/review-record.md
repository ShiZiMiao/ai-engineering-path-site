# 第 1 章代码审查记录（从感知机到神经网络）

## 意图

把“感知机只能画一条直线 → 加隐藏层换坐标 → 前向矩阵 → 反向传播 → NumPy
训练”这条链落成可运行的最小代码。主线只解决 XOR 四点；两月牙是选做。
不引入 PyTorch，第 2 章再用 autograd 替换手写 backward。

## 改动

- 新增 `code/shiguang/foundation/ch37/`：
  - `data.py`：XOR 四点、两月牙生成（seed=411）；
  - `nn_numpy.py`：Sigmoid、初始化、手工权重、前向、BCE、反向、更新、训练、
    预测、数值梯度、梯度检查；
  - `main.py`：`train` / `predict` / `grad_check` 三个子命令；
  - `make_figures.py`：4 组 light/dark SVG；
  - `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
  - `tests/`：数据、前向、反向/梯度检查、训练 smoke、数值稳定、练习 skip；
  - `README.md`、`DATA_NOTES.md`、`pyproject.toml`、`requirements.txt`、
    `CHECKLIST.md`。
- 新增正文 `book/foundation-lower/01-perceptron-to-neural-network.qmd`。
- 新增 `book/assets/images/chl01/` 下 4 组 8 个 SVG（手绘示意版）。
- 新增 `book/foundation-lower/part-4.qmd`；本章按顺序加入 `book/_quarto.yml`；
  `_quarto-publish.yml` 由主编在发布时处理。
- 新增 `.github/workflows/chl01.yml`。
- 新增 `review-record/chl01.md`；更新 `GLOSSARY.md`、`DEPENDENCIES.md`、`STYLE.md`。

## 我跑了什么

- **主编第 3 轮复跑**：`ruff check .` 通过；`ruff format --check .` 通过；
  `python -m pytest -q` 为 13 passed、6 skipped；`python main.py train` 为
  `loss: 0.7462 -> 0.0022`、4/4；`python main.py grad_check` 为
  `worst 6.01e-11`、PASS。
- **写作会话未执行** Python/Quarto/CI；以上以主编复跑为准。
- 没有运行 `make_figures.py`；8 个 SVG 是按同一口径手绘的示意版，不是脚本输出。

## 我查了什么（静态核对）

- 手算 §4 前向：`x=(0,1)`、手工权重放大 4 倍 → `z1=(2,2)`、`a1≈0.8808`、
  `z2≈1.0464`、`a2≈0.7401`、`L≈0.301`；与 `test_forward.py` 的断言一致。
- 手算 §5 反向：`delta2=-0.260`、`dW2≈-0.229`、`db2=-0.260`、
  `delta1≈(-0.109,-0.109)`、`dW1=[[0,0],[-0.109,-0.109]]`、`db1=(-0.109,-0.109)`。
- 1/n 口径：`delta2=a2-y` 是**未归一化误差**，`dW2`/`dW1` 末尾除以 `n`，
  `db2`/`db1` 用 `mean`；`dL/dz2=delta2/n`；`grad_check` 默认单点，和手算一致；
  `--all` 用四点平均。
- 全零初始化：`W1/b1` 梯度为 0，`W2` 两行相同（XOR 四点平衡，均值为 0）；
  输出是常数 0.5，BCE=0.6931，accuracy=2/4；与正文失败对照一致。
- BCE 数值稳定：`p` 裁剪到 `[1e-12, 1-1e-12]`；Sigmoid 裁剪 `z` 到 ±500。
- 形状：`X(4,2) @ W1(2,2) + b1(2,) -> (4,2)`；`a1(4,2) @ W2(2,1) + b2(1,) -> (4,1)`。
- 路径：正文 `foundation-lower/01-perceptron-to-neural-network.qmd`；图片
  `../assets/images/chl01/`；代码 `code/shiguang/foundation/ch37/`；未写到其他册。
- 图：4 组 × light/dark，文件名与正文引用一致；图 1/2/3/4 都有 `@fig-` 引用，
  alt 完整。图 3 的引用是本轮补的。

## 发现与修正

- `main.py` 最初 import 了未使用的 `bce_loss`，已删除（F401 风险）。
- `predict` 改用 `hand_params()` 而不是训练后的参数，目的是让 §4 手算与
  `python main.py predict --x 0 1` 的输出逐项对上；训练仍用随机初始化。
- `grad_check` 默认单点，避免“手算 n=1、代码 n=4”对不上；`--all` 明确取平均。
- 第 2 轮修正：I001 import 顺序；`test_numerics` 用 `approx`；
  `test_practice` 逐函数真测试；`test_train` 4/4 与 `<0.01`；
  `main.py` FAIL 退出码；正文/README 用实际读数与 1/n 标签。
- 第 3 轮修正：`dL/da2` 补 `1/n`；感知机 AND 例子按 3/4 错、误报/漏报重写；
  `grad_check` 填实际 `6.01e-11`；图 4 图注/SVG 统一“随机曲线/非实测”；
  树模型、隐藏层参数、术语英文、历史引用、下册章号等按反馈修正。

## 残余风险

- **未执行（写作会话）**：Quarto/CI/`make_figures.py`；代码门已由主编复跑通过（13 passed/6 skipped、ruff/format、train/grad_check）。
- **seed 收敛**：seed=7 主编复跑为 0.7462 -> 0.0022、4/4；其他 seed 未验证；正文保留 `--seed 1` 退路。
- **具体读数**：`grad_check` 已填 6.01e-11；`loss` 已用 0.7462 -> 0.0022；p 列是四舍五入量级。
- **图**：SVG 是手绘示意版，`make_figures.py` 未执行；图 4 的 epoch 0 已改成曲线，loss 纵轴标注改为 0.8。
- **链接**：1969 年 MIT Press 书页链接对应 1988 扩展版，已在正文注明；1986 年
  Nature DOI 为常用值，未联网核对。发布前需逐条点开确认。
- **跨平台**：macOS/Linux/真机深色未验证；`book/_quarto.yml` 的 lower 章号/图片 404 未渲染验证。

## 结论

代码与正文已落盘；主编复跑 `ruff/format`、`pytest`（13 passed/6 skipped）、
`train`、`grad_check` 通过。G2/G6 的代码门通过；Quarto/CI/`make_figures.py`
仍未验证。G8 的“我跑了什么”以主编复跑为准，写作会话未执行。
