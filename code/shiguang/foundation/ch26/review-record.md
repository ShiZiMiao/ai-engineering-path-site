# ch26 review record

> 状态：**收尾完成，内容评审通过（主编审核 + 读者试读）**。作者环境尝试执行 `python main.py check`、`pytest`、`quarto` 等命令，均被 Bash 权限拦截，进程未启动；主编复跑见 §3（`main.py check/descent/contour` 通过，非图测试 19 passed/8 skipped，图函数无缺字警告）；ruff/format/compileall/figures 写盘/Quarto/CI 仍未验证，工程门不签“完成”。

## 1. 意图

用第 25 章留下的“给定损失，怎么知道往哪边调、调多少”作入口，讲清导数作为敏感度、链式法则、一维/二维全量梯度下降；L3 点到收敛条件、条件数、局部最小/鞍点与 SGD 的位置。目标是让读者能手推一个平方误差的梯度、跑通一维/二维 GD、解释学习率与停止条件，并说清 GD 找不到什么。

## 2. 本轮改动（第 2 轮修改）

- 位移符号统一为“参数变化 `Δk = −α f'(k)`；位移大小 `|Δk| = α|f'(k)|`”；二维写 `Δθ = −α∇L`，比较幅度时用 `|Δb|`/`|Δa|`。
- §1/§6/§7 的“梯度下降保证/找到局部最小”改为条件表述；README 同步。
- §2 单变量“鞍点”改为“拐点”，并注明鞍点要到多变量才讲。
- 下一章问题改为第 27 章“监督/无监督、特征/标签、训练集/验证集/测试集、过拟合直觉”，模型评估指标明确放到第 29 章；§7 常见坑同步。
- 必做 2 增加指定点与手算值表；必做 4/6 说明从 `trace.params`/`trace.losses` 取每步/路径。
- 补“梯度范数”定义：1 维 `abs(f'(k))`，2 维 `sqrt((∂L/∂a)²+(∂L/∂b)²)`。
- §4/§7 命令说明改为与实际 CLI 一致：`descent` 打印最终参数/损失/停止原因，轨迹在 trace；`contour` 打印起点梯度与最终结果，路径图由 `figures` 生成。
- `GLOSSARY.md` 补梯度下降、梯度范数、反向传播、二阶导数、曲率、数值导数、中心差分、超参数；曲率/二阶导数标为 L2 术语（§6 L3 用其收敛边界）；学习率定义改为比例系数与带符号参数变化。
- `make_figures.py` 与 SVG 把 `2eᵢxᵢ` 改为 `2*e_i*x_i`，把 `−∇L` 改为“负梯度方向”；`tests/test_figures.py` 增加缺字检查；书内只写 4 张核心图的 8 个 SVG，L3 图只进 `exports/`，测试改为 18 个路径。
- `main.py` 删除未使用的 `logging.basicConfig`/`logger`，CLI 只用 `print` 输出用户结果。
- `losses.quadratic_1d` 增加标量/ndarray 的 overload，匹配绘图调用。
- 概念预算改为 C26-3 梯度下降（§4–§5；§6 是 L3 扩展）；`k*=280/260`/`L_raw≈0`、7.69%、`iterations=188` 统一；正文删去“报告写未验证”的作者自检句；补 `np.mean`/`np.linalg.norm` 官方链接。

## 3. 我跑了什么

### 作者环境（本轮）

尝试过、全部被 Bash 权限拦截，**没有 stdout/stderr/exit code**：

- `python main.py check`（在 `code/shiguang/foundation/ch26`）
- `pytest` / `py -3.12 -m pytest -q`
- `python -m compileall -q .`
- `quarto render book`
- `py -3.12 pipeline/bookpipe.py words --chapter 26`

只有 `python --version` 可执行（3.14.5），不能用于跑代码/测试/Quarto。

### 主编复跑（本轮审阅提供，不是作者环境）

- `main.py check/descent/contour` 通过。
- 非图测试 19 passed、8 skipped。
- 全部图函数无缺字警告。
- 未提供 stdout/退出码/Python 版本；ruff/format/compileall/figures 写盘/Quarto/CI 未复跑。
- 该复跑发生在 `main.py` 删 logging、`make_figures` 只写 4 核心图、`test_figures` 改 18 路径之前；这些改动后未复跑。

## 4. 我查了什么（静态）

- 章节结构：7 个编号节 + 1 个 unnumbered 章末块；TOC、DEPENDENCIES、GLOSSARY 已同步。
- 图路径：正文 4 个 `@fig-ch26-*` 引用与 `book/assets/images/ch26/` 8 个 SVG 一一对应；无 `fig-26-5` 悬空引用。
- 案例口径：260/280 来自案例圣经 §5.1；280 标为最终挂牌价、非成交价；7.69% 标为加价幅度、非利润率；3 个 (x,y) 标构造点；二维函数标玩具函数。
- 术语：GLOSSARY 已补 C26 核心术语；正文首次出现给英文/定义/类比。
- 测试函数静态计数：5+5+2+5+8+4=29；其中 practice 8 个 skip。主编复跑非图测试 19 passed/8 skipped；图测试与全量 pytest 未跑，预期全量为 21 passed/8 skipped，但不能替代实测。
- 字数：`grep` 粗口径 total=8,851、head=558，正文（total−head）=8,293；未扣代码块内 CJK，`bookpipe words` 未跑。
- 禁词：未出现“显然/易得/众所周知”；未出现设计矩阵/`X.T @`/SGD 实现。

## 5. 发现

- 第 1–3 轮修改及收尾小修的主编/试读点已逐条落实；作者环境仍没有运行证据，主编复跑部分见 §3。
- 书内 8 个 SVG 是手写静态图，不是 `make_figures.py` 输出；`test_no_missing_glyphs` 只能检查代码生成结果，不能证明手写图视觉可读。
- `make_figures.py` 仍生成可选 L3 图 `fig-26-5`，正文未引用；运行 `figures` 会多出 2 个 L3 PNG（只在 `exports/`，不写书内 SVG）。
- `pipeline/state/ch26.json` 仍是 `stage: new`，且没有 `ch26-task-book.md` 存档；本轮未改 `pipeline/`（按要求）。

## 6. 结论

**内容评审通过（主编审核 + 读者试读）；工程门未签“完成”。** 内容和静态边界已按三轮意见修改；主编复跑 `main.py check/descent/contour` 与非图测试 19 passed/8 skipped，图函数无缺字警告；但作者环境无法执行，ruff/format/compileall/figures 写盘/Quarto/CI 仍未验证。不能在 review record 里把部分复跑写成全量通过。

## 7. 残余风险

- P0：作者环境未执行；主编复跑仅覆盖 `main.py check/descent/contour` 与非图测试，其他 CLI/图测试/ruff/Quarto 仍未验证。
- P0：`bookpipe words` 未跑；`grep` 粗口径正文 8,293，低于 8,300 约 7 字；仍需复核。
- P1：8 个手写 SVG 未做视觉检查；`make_figures` 的 PNG 也未生成。
- P1：Quarto 渲染、图注/交叉引用、light/dark 视觉未验证。
- P2：macOS/Linux/CI/中文字体未验证。

## 8. 复跑清单（需授权后执行）

在 Python 3.12 环境逐条执行，记录 Python/包版本、stdout、退出码；全绿前不把状态改为“已复核”。

1. `cd code/shiguang/foundation/ch26 && python -m pytest -q`
2. `python main.py pricing/derivative/chain/descent/lr/contour/gradcheck/check`
3. `ruff check .`、`ruff format --check .`、`python -m compileall -q .`
4. `python main.py figures`（覆盖手写 SVG）或先确认手写图可接受
5. `python pipeline/bookpipe.py words --chapter 26`
6. `quarto render book` 与双主题视觉检查
