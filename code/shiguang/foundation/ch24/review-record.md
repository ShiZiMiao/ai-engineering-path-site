# ch24 review record

> 状态：内容评审通过（主编 + 读者）；代码/测试/渲染未在本轮执行，只能签“静态检查通过、运行未验证”。

## 1. 意图

用第 20/21/22 章的 56 条订单明细/44 个订单，演示：订单级 32/44 与明细级 44/56 的差别、金额 n=39、Bernoulli/二项分布、期望/方差、2×2 条件概率、贝叶斯基础率、采样模拟，以及 L3 熵/交叉熵/KL。

## 2. 改动

- 新增 `code/shiguang/foundation/ch24/`：`load.py`、`probability.py`、`sampling.py`、`information.py`、`main.py`、`make_figures.py`、`practice.py`、`tests/`、`README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`；根 `.github/workflows/ch24.yml` 为实际 CI，章内 `ci.yml` 只随章复制。
- `orders.csv`/`products.csv` 从 ch22 复制；未改 ch01–ch23。
- 图片按 AGENTS §7.0 放 `book/assets/images/ch24/`；仓库根 `assets/images/ch24/` 的 8 个旧文件是迁移前占位，正文/代码不再引用，待清理。
- 新增 `book/assets/images/ch24/` 的 4 图 × light/dark SVG；`book/foundation-upper/24-probability-intuition.qmd`。
- 同步 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`；`docs/case-shiguang.md` 新增 §6.6（第 24 章教学说明）。

## 3. 我跑了什么

本轮没有可用的 Python/Quarto 执行权限，因此**没有运行**：

- `python main.py summary/distributions/expectation/bayes/sampling/info/figures/check`
- `python -m pytest -q`
- `ruff check .` / `ruff format --check .`
- `python -m compileall -q .`
- `python pipeline/bookpipe.py words --chapter 24`
- `quarto render book`

因此不能声称代码、测试、图表生成或渲染通过。书内 4 图仍是手写 SVG；本轮已按公式与 seed=42 实跑修正图 24.1 柱高、图 24.3 柱高/p 线/x 轴 40 刻度/区间计数（996/4）与图 24.4 坐标，但 `make_figures.py` 的生成结果仍未核对。

## 4. 我查了什么（静态）

- 数据口径：60/56/44/8/39/8060；订单 32/6/4/2；明细 44/6/4/2；品类 20/13/14/7/2；44=32+12、56=44+12；2×2 16/4/28/8；26/34=76.5%；39=44−5。
- 金额：均值 206.67、中位数 150、Q1 62.5、Q3 240、IQR 177.5；样本标准差约 233.45（ddof=1）、总体约 230.44（ddof=0）；4×840=3360，占 41.7%。
- 概率：Bernoulli/二项 PMF、E/Var、条件概率 16/20、贝叶斯 90/585=15.4%、10% 基础率 66.7%。
- 信息论：H(0.8)≈0.7219 bits、H(p,q=0.5)=1.0、KL≈0.2781；nats≈0.5004。
- 代码静态检查：导入路径、函数签名、pandas 清洗、`drop_duplicates`、`std(ddof=1)`、`default_rng(42)`、图 24.1–24.4 的 alt/双主题路径。
- 未验证：pytest/ruff/compileall/Quarto/代码生成图与手写 SVG 的一致性。

## 5. 发现

- 56 条明细来自 44 个订单；12 个双明细订单都是已完成，因此明细级 44/56 高于订单级 32/44；正文已把这一点写成分析单位差异，而不是“明细更容易完成”。
- 39/56=69.6% 只是金额可用明细占比；正文已避免把它叫完成率。
- 2×2 的非数码含 2 行 `SP099` 未匹配；排除后 26/34=76.5% 只作脚注对照。
- 贝叶斯 1%/90%/5% 是构造示例；正文已标“不是平台审核比例/规则”。
- 代码生成图尚未跑；手写 SVG 已按公式与 seed=42 实跑修正数值/坐标/刻度/计数，但仍不保证与 `make_figures.py` 的像素一致。

## 6. 结论

**运行未验证，不能签“代码/测试/渲染通过”。** 静态结构、数据口径与正文口径已对齐；图 24.1/24.3/24.4 已按公式与 seed=42 实跑修正（含 24.3 x 轴 40 刻度、996/4）；仍需要可执行环境复跑主命令、pytest、ruff、compileall、`figures`、字数门与 Quarto 后再签收。

## 7. 残余风险

- P0：本轮未跑任何 Python 命令；代码可能存在语法/导入/API 错误（例如 pandas 版本、matplotlib 字体、`FancyBboxPatch` 参数）。
- P1：`make_figures.py` 生成图与手写 SVG 可能不一致；需复跑 `figures` 覆盖并做双主题视觉检查。
- P1：`quarto render book` 未跑；图 24.1–24.4 的路径/alt/双主题未实际渲染。
- P1：`pytest`/`ruff`/`compileall` 未跑；`requirements.txt` 的 pandas==2.3.2 未在本机验证。
- P2：macOS/Linux/CI/中文字体未验证。
- P2：`docs/case-shiguang.md` §6.6 已登记；正文/README 引用 §6.3/§6.4/§6.6。
