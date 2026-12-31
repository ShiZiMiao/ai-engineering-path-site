# ch22 交付检查清单

> 交付前逐项打勾；没跑的命令写“未跑”，不要写“通过”。

## 数据与口径

- [ ] `orders.csv`、`products.csv` 从 ch21 复制，逐字节一致。
- [ ] `load.py` 复现 60/56/44/8/39/5/2/8060；测试断言通过。
- [ ] `SP099` 2 行保留并标“未匹配”；5 行金额缺失不填 0。
- [ ] 箱线图 n=37 = 39−2 行未匹配；`products` 仍 8 行。
- [ ] 4 条 840 = 3360 元 = 41.7% GMV；数码 5760 元 = 71.5%。
- [ ] 无 `created_at`；正文/README 不写时间趋势。

## 代码

- [ ] `python main.py summary` 输出与 README 一致。
- [ ] `python main.py charts` 写 5 张图到 `exports/`。
- [ ] `python main.py report` 写 `exports/report.md`。
- [ ] `python main.py check` 输出 `counts ok`。
- [ ] `pytest` 通过；`test_practice.py` 默认 skip。
- [ ] `ruff check .`、`ruff format --check .`、`compileall` 通过（或记录未跑）。
- [ ] `exports/`、`.venv/`、`__pycache__/` 不进 Git。

## 图表

- [ ] 5 张数据图 + 1 张 EDA 循环 Mermaid。
- [ ] 5 张图各有 light/dark 两版，共 10 个资产，放 `assets/images/ch22/`。
- [ ] 每图有标题、轴/单位、n、图注、alt。
- [ ] 浅色/深色都实际看过；中文没有方块。
- [ ] Mermaid 用 `{mermaid}` + `flowchart-v2`，看过渲染结果。
- [ ] 没有装饰性动画/3D/双轴图。

## 章节

- [ ] 章首前置/设备/读法/目标/产出物/本章问题/下一章问题齐全。
- [ ] 8 个编号 H2 + 1 个 unnumbered 章末块。
- [ ] 概念簇 3 个；EDA/图形编码作方法，不单列。
- [ ] L1/L2/L3 与验收一致；L3 可跳过。
- [ ] 练习分必做/选做/挑战；必做与挑战不重复。
- [ ] 字数：`python pipeline/bookpipe.py words --chapter 22` 目标 8,000、上限 8,300。
- [ ] 无“显然/易得/众所周知”；不写“显著”/因果。

## 文档与发布

- [ ] `_quarto.yml` 已加 ch22；`published.txt`/`_quarto-publish.yml` 未动。
- [ ] `DEPENDENCIES.md`、`GLOSSARY.md` 已同步。
- [ ] `docs/case-shiguang.md` §6.4 的 39 行登记句交主编，未擅自改。
- [ ] ch21 README 单句修正已单独记录；ch21 正文/代码/测试未动。
- [ ] `review-record/ch22.md` 与 `code/shiguang/foundation/ch22/review-record.md` 已写。
- [ ] 未 commit、未 push、未发布。
