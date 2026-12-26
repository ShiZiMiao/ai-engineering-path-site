# ch26 交付检查清单

> `[x]` = 已复核；`[ ]` = 未验证/待补。详细证据见 `review-record.md`。
> 当前状态：收尾完成，内容评审通过（主编审核 + 读者试读）；工程门/图表门/字数门/渲染门/CI 未由本机复跑；主编复跑非图测试 19 passed/8 skipped；书内 SVG 为手写静态图。

## 数据与口径

- [x] 不新增数据集，不读 `orders.csv`/`products.csv`，不做数据卡。
- [x] §1 只用案例事实 260/280；280 标注为运营建议后卖家最终挂牌价，不是最初 300、不是成交价。
- [x] 7.69% 标注为相对 260 的加价幅度，不是利润率。
- [x] §1 损失标注为教学构造，不是 P1 模型/平台规则。
- [x] §3 的 3 个 (x,y) 标注为构造教学点，不是订单/商品数据。
- [x] §5 的二维函数标注为玩具函数，不是真实模型。
- [x] 正文不教“特征/标签/训练集”，只在第 27 章问题中点名；不写矩阵梯度；不出现 `X.T @`；SGD/momentum/Adam 只点名。
- [x] 正文区分 §1 的 k（参考价倍数）与 §3 的 k（预测系数）。

## 代码

- [x] `losses.py`、`derivatives.py`、`descent.py`、`pricing.py`、`main.py`、`make_figures.py`、`practice.py` 已写。
- [x] CLI 包含 `pricing` / `derivative` / `chain` / `descent` / `lr` / `contour` / `gradcheck` / `figures` / `check`。
- [x] `pricing` 输出原始/缩放损失、梯度、最优点与方向；只做 k/L/梯度演算表。
- [x] 一维/二维 GD 只做全量更新；二维只写 a、b 两个分量的显式更新。
- [x] `gradient_descent_1d`/`2d` 返回 `params`/`losses`/`converged`/`stop_reason`。
- [x] 没有 `default_rng`、SGD/momentum/Adam 实现、网络/框架代码或矩阵梯度。
- [x] 主编复跑 `python main.py check/descent/contour` 通过。
- [ ] 其余 `python main.py ...` 子命令未运行；预期输出未全部实测。

## 测试与工程门

- [x] `tests/test_losses.py`、`test_derivatives.py`、`test_descent.py`、`test_pricing.py`、`test_practice.py`、`test_figures.py` 已写。
- [x] `practice.py` 8 个 TODO；`test_practice.py` 8 个 skip。
- [x] `requirements.txt`、`pyproject.toml`、`.gitignore` 已写。
- [ ] 全量 `pytest` 未跑（作者环境阻塞）；主编复跑非图测试 19 passed、8 skipped；图测试/全量未跑。
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .` 未运行（**阻塞：Bash 权限**）。
- [x] 根 `.github/workflows/ch26.yml` 已写；未在 CI 跑。
- [ ] `README.md`/`CHECKLIST.md`/`review-record.md` 已写，但未用实际复跑值校正。

## 图表

- [x] 4 张核心图：切线、链式法则计算图、一维 GD、二维等高线。
- [x] 每图 light/dark 成对，放 `book/assets/images/ch26/`，正文用 `../assets/images/ch26/...`。
- [x] 每图有 `fig-alt`；正文先说明图解释什么，再引图。
- [x] 不做动画。
- [x] L3 数值导数误差图未放入正文；`make_figures` 只把 L3 PNG 写到 `exports/`，不写书内 SVG。
- [ ] 书内 8 个 SVG 是手写静态图，不是 `make_figures.py` 输出；`figures` 未运行。
- [ ] 未做 light/dark 视觉检查、Quarto 渲染、SVG 浏览器检查。

## 文档同步

- [x] `book/foundation-upper/26-derivatives-gradient-descent.qmd` 已写，7 个编号节 + 1 个 unnumbered 章末块。
- [x] `book/_quarto.yml` 已加入 ch26。
- [x] `DEPENDENCIES.md` 已加入第 26 章行，覆盖改为第 1–26 章。
- [x] `GLOSSARY.md` 已补梯度下降、梯度范数、反向传播、二阶导数、曲率、数值导数、中心差分、超参数等；学习率改为“比例系数”。
- [x] `published.txt` / `_quarto-publish.yml` / `publish.yml` 未改（符合“发布配置不动”）。
- [ ] 未 commit/push。

## 字数与渲染

- [ ] `pipeline/bookpipe.py words --chapter 26` 未运行；`grep` 粗口径 total=8,851、head=558，正文（total−head）=8,293，需 `bookpipe` 复核。
- [ ] `quarto render book` 未运行；SVG/图注/交叉引用未检查。
- [ ] 未在 Python 3.12 目标环境复跑；macOS/Linux/CI/中文字体未验证。
