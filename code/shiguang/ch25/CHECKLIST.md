# ch25 交付检查清单

> `[x]` = 已复核；`[ ]` = 未验证/待补。详细证据见 `review-record.md`。
> 当前状态：核心 CLI、pytest、ruff 由主编复跑过；`figures`、`compileall`、Quarto/CI 仍未跑，书内 SVG 仍是手写图。

## 数据

- [x] `orders.csv`/`products.csv` 从 ch24 复制，字段与口径一致。
- [x] 60 原始明细 / 56 唯一明细 / 44 订单 / 8 商品 / 39 金额行 / 8060 GMV 写死并核对。
- [x] 订单状态 32/6/4/2、明细状态 44/6/4/2、2×2 16/4/28/8 写死并核对。
- [x] 44=32+12、56=44+12；12 个双明细订单都是已完成。
- [x] 39=44−5；39/56=69.6% 只叫“成交额可用明细占比”。
- [x] 正文/README 标“合成教学样本；订单级 32/44 是样本教学口径，不是平台完成率”。
- [x] A/B 模拟登记在 `docs/case-shiguang.md` §6.7：卖家侧、listing 级、4,000/组、10%/12.5%、seed=42、1pp 教学阈值；不是平台真实实验/P1 上线。
- [x] 不写“一卖家一 listing”为平台事实；不写纠纷率/异常低价率；风险提示只作 L3 析因一句例子。

## 代码

- [x] 主编复跑：`summary`、`ci`、`test`、`effect`、`ab`、`coverage`、`bootstrap`、`permutation`、`power`、`peeking`、`check` 均可运行。
- [x] `ab` 复跑值：control=391/4000、treatment=488/4000、diff=2.42pp、p=0.0005；护栏未模拟时 `decision=ship_pending_guardrail`。
- [x] `coverage` 复跑值：916/1000=0.9160；精确覆盖率 normal=0.9248、wilson=0.9395。
- [x] `bootstrap` 复跑值：[140.89, 284.23]；t 区间 [130.99, 282.34]。
- [ ] `python main.py figures` 未跑；书内 5 图仍是手写图，不是 `make_figures.py` 输出。
- [x] `python main.py check` 复跑通过；本次修改后未复跑。

## 测试与工程门

- [x] 主编复跑（修改前）：`pytest` 28 passed、8 skipped；`ruff check .`、`ruff format --check .` 通过。
- [ ] 本次新增 2 个 practice TODO、图函数改动后未复跑 pytest/ruff。
- [ ] `python -m compileall -q .` 未跑。
- [x] `README.md` 记录安装、命令、实际输出与边界。
- [x] `review-record.md` 记录复跑来源与未跑项。
- [x] `exports/`、`.venv/`、`__pycache__/` 在 `.gitignore`。
- [x] 根 `.github/workflows/ch25.yml` 已新增；未在 CI 环境跑。
- [x] `requirements.txt` 已锁 `scipy==1.16.0`。
- [ ] `scipy==1.16.0` 未在目标 Python 3.12 环境复跑。

## 图表

- [x] 正文 4 张核心图 + 1 张 L3 图：抽样分布、覆盖率、2×2 差异、A/B 决策表、bootstrap 区间。
- [x] 图路径在 `book/assets/images/ch25/`，light/dark 成对，`fig-alt` 齐全。
- [x] 图 25.1 改为正态近似曲线，不再冒充 1,000 次直方图。
- [x] 图 25.2 改为名义/正态/Wilson/模拟四项覆盖率柱状图，数值与复跑一致。
- [x] 图 25.3 图注第一行写“非独立，区间无效”。
- [x] 图 25.4 改为决策表，含护栏层与本次复跑摘要；不再有“是/否”箭头。
- [x] 图 25.5 改为 bootstrap/t 区间对比，不再画 3,000 次直方图。
- [x] 不做动画；Mermaid 链路图只用 `flowchart LR`。
- [ ] 10 个书内 SVG 仍是手写图，未由 `make_figures.py` 生成；复跑后应覆盖。
- [ ] Mermaid 未渲染/未做视觉检查。

## 文档同步

- [x] `book/foundation-upper/25-statistical-inference.qmd` 已写，进 `_quarto.yml`（ch24 后、附录前）。
- [x] `DEPENDENCIES.md` 补第 25 章行，覆盖改为第 1–25 章。
- [x] `GLOSSARY.md` 补 C25 术语；把函数“参数”改为“函数参数”，新增“总体参数”。
- [x] 跨章引用写“基础·上第 25 章”。
- [x] `published.txt` / `_quarto-publish.yml` / `publish.yml` 不改。
- [x] 未 commit/push。
- [x] `docs/case-shiguang.md` §6.7 已登记；§8 变更记录加一行。
