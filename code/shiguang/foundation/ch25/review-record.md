# ch25 review record

> 状态：收尾完成，内容评审通过（主编审核 + 读者试读）；核心 CLI/pytest/ruff 已由主编复跑，`figures`/`compileall`/Quarto/CI 仍未跑，书内 SVG 仍是手写图（已按复跑值重画）。

## 1. 意图

用第 24 章的 44 个订单/56 条明细，讲清抽样分布与标准误、置信区间、假设检验与 p 值、效应量，以及卖家侧 A/B 教学模拟；L3 给 bootstrap、置换检验、辛普森悖论与复杂实验设计的边界。目标是让读者能对“32/44 换一批会怎样”“80.0% vs 77.8% 的 2.2pp 是不是噪声”给出有假设、有区间、有边界的回答。

## 2. 改动

- 新增 `code/shiguang/foundation/ch25/`：`load.py`、`inference.py`、`experiments.py`、`resampling.py`、`main.py`、`make_figures.py`、`practice.py`、`tests/`、`README.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- `orders.csv`/`products.csv` 从 ch24 复制；未改 ch01–ch24。
- 新增 `book/foundation-upper/25-statistical-inference.qmd`；4 张核心图 + 1 张 L3 图；`book/assets/images/ch25/` 下 10 个 SVG 为手写图，已按复跑值重画。
- 同步 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`；新增根 `.github/workflows/ch25.yml`。
- 新增 `docs/case-shiguang.md` §6.7（A/B 教学模拟）与 §8 变更记录一行。
- `published.txt` / `_quarto-publish.yml` / `publish.yml` 未改；未 commit/push。

## 3. 运行与复跑

本轮修订没有直接执行 Python/Quarto；以下结果来自主编/读者复跑（Python 3.13 环境，非 README 的 3.12 锁定组合）：

- `python main.py summary`：60/56/44/8/39/8060、32/44、2×2 均正确。
- `python main.py ci`：正态/Wilson/金额 t 区间可打印；金额 t 区间 `[130.99, 282.34]`。
- `python main.py test`：`p=0.8460`，有“非独立”警告。
- `python main.py effect`：绝对差、相对提升、OR 可打印。
- `python main.py ab`：control=391/4000、treatment=488/4000、p=0.0005；修改后护栏未模拟时返回 `ship_pending_guardrail`。
- `python main.py coverage`：916/1000=0.9160；精确覆盖率 normal=0.9248、wilson=0.9395。
- `python main.py bootstrap`：[140.89, 284.23]；t 区间 [130.99, 282.34]。
- `python main.py permutation`：置换 p=0.0010；z 检验 p=0.0005。
- `python main.py power`：2.5pp 功效 0.950；1pp 功效 0.795。
- `python main.py peeking`：假阳性率 0.1400。
- `python main.py check`：修改前通过；修改后未复跑。
- `pytest`（修改前，排除 `tests/test_figures.py`）：28 passed、8 skipped；`ruff check`/`format --check` 通过。
- `figures`/`test_figures`/`compileall`/Quarto/CI：未跑。

## 4. 本轮修正

- 覆盖率口径：正文、`main.py coverage`、图 25.2、README 统一为“名义 95% ≠ 实际覆盖率”；正态精确 92.48%、Wilson 93.95%、1,000 次模拟 91.6%。
- 图 25.4：改为决策表，加入退款率护栏层；`decide()` 增加 `guardrail_ok`，护栏未知时返回 `ship_pending_guardrail`，不再直接 `ship`。
- 图 25.1/25.2/25.5：改为正态近似曲线、覆盖率柱状图、区间对比图；删除“1,000 批直方图/3,000 次直方图”的虚假可复现断言。
- 正文：补 H1、Wilson 公式、t 分布/df、双侧、非合并 SE 公式、本地 import 运行目录；修改 bootstrap“接近”表述并给出实际值；A/B 统一舍入为 2.42pp（README 原始 `diff=0.0242`）。
- 练习：新增 `simulate_ab`、`summarize_ab` 两个 TODO 与测试，L2 的 A/B 验收有练习支撑。
- 文档：README 删除“本轮未执行/静态占位”等过程自述；GLOSSARY 把函数“参数”改为“函数参数”，新增“总体参数”；`requirements.txt` 锁 `scipy==1.16.0`。

## 5. 发现

- 2×2 的根本问题是观测不独立（12 个双明细订单），不是 p 的大小；正文已区分“这批数据看不出差异”与“证明无差异”。
- 正态区间在 n=44、p≈0.727 下实际覆盖率不足 95%；这不是代码错，而是名义置信水平与实际覆盖率的差异，正文已解释。
- A/B 本次复跑统计门槛通过，但护栏未模拟；代码改为 `ship_pending_guardrail`，避免把“统计上可上线”当成最终上线。
- bootstrap 与 t 区间宽度接近但位置不同；正文已给出实际数字，不再说“两者接近”。
- 书内 10 个 SVG 仍是手写图，虽已按复跑值重画，但不是 `make_figures.py` 输出；发布前应复跑 `figures` 覆盖。
- 正文 CJK 在本轮修改后约 8,260（粗略 `grep` 口径，未用 `bookpipe` 复核）；需用 `bookpipe` 确认。

## 6. 结论

**收尾完成，内容评审通过（主编审核 + 读者试读）；核心 CLI/pytest/ruff 有复跑证据，图表/compileall/Quarto/CI 仍未验证。** 覆盖率、A/B 决策、H1/Wilson/t、练习支撑、README/术语/版本锁定已修；发布前仍需跑 `figures`/`test_figures`/`compileall`/`bookpipe words`/`quarto render`，并用代码输出覆盖手写 SVG。

## 7. 残余风险

- P1：10 个书内 SVG 仍是手写图，不是 `make_figures.py` 输出；数值已按复跑对齐，但 `figures` 未跑。
- P1：正文约 8,260 字；`bookpipe words` 未跑，最终字数待复核。
- P1：本次新增 2 个 practice TODO、图函数与 `decide()` 改动后，pytest/ruff 未复跑。
- P1：`compileall`、`test_figures`、Quarto 渲染、Mermaid 视觉未验证。
- P1：`scipy==1.16.0` 未在目标 Python 3.12 环境复跑；复跑环境是 3.13。
- P2：macOS/Linux/CI/中文字体未逐一验证。
