# 第 40 章自检清单

> 勾选规则：`[x]` = 已静态核对，或已有书中复跑读数；`[ ]` = 未执行/未验证，
> 不因“应该能过”而勾选。ruff/pytest/Quarto/CI 未跑就保持未勾选。

## 结构与教学

- [x] 8 个编号 H2 + 1 个 unnumbered 章末块；没有第 9 节。
- [x] 章首含前置、设备、读法、目标、产出物、本章问题、下一章问题。
- [x] 折叠 callout 含时效/分册/概念预算/层级/工具层/工程门/写法/数据边界/算力与验证。
- [x] 概念簇 3 个：C04-1 训练症状与排查顺序、C04-2 三个初步探针、C04-3 可复现调试闭环。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过；没有把 L3 塞进 L1。
- [x] 每节先问题/直觉，再代码/公式，再边界；没有“显然/易得/众所周知”。
- [x] 十种原因固定四层 3/3/2/2；每条是原因族，与 §6 atlas 1:1。
- [x] 十种只解释 train loss；val 分支与 loss/acc 分支标“不是本章十种原因”。
- [x] 第 39 章不设门槛；基础上第 6 章只作软件调试手法回链，不进前置/验收。

## 代码

- [x] 主编已复跑 baseline final/init-loss/smoke/atlas；初始 loss 改用 0/1 混合 batch，旧的单类 batch 读数已作废。
- [x] 十种故障 flag 与 `bugs.py`、§2 表、§6 atlas 名称一致。
- [x] `no-scale` 跳过标准化；基线用 train 统计量标准化，val 复用。
- [x] `nan` 同时注入 x 与标签；`capacity` 用 `LinearModel`；`partial-optimizer` 只优化最后一层。
- [x] `data_health` 含 x/标签 NaN/Inf、常量列、重复列、行数一致。
- [x] `TrainConfig` 含 optimizer/device；config 快照的 command 记录实际参数。
- [x] `practice.py` TODO 1–3、5 与必做对应；TODO 6–8 与 L3 挑战对应。
- [x] `requirements.txt` 不锁 `+cpu`；README 给 CPU 安装命令。
- [x] 第 5 轮复核：pytest 24 passed / 8 skipped；ruff check/format 通过；compileall/Quarto 未跑。
- [ ] CI 只覆盖 CPU；Actions 未实跑，不能写“CI 通过”。

## 数据与事实

- [x] 合成数据标“不是拾光集市平台数据，不对应真实字段”；不写入案例圣经。
- [x] 十种原因是教学地图，不声称覆盖所有故障，不给未经验证的比例。
- [x] 初始 loss 基线写明平衡/不平衡二分类公式；不把初始 loss 当模型质量。
- [x] 单批过拟合写明“PASS 不代表泛化”；不把它当模型评测。
- [x] 同 seed 写明“只控制随机源”；不承诺逐位一致。
- [x] 不写 GPU 结论；GPU 非确定性只在正文 L3/选做点名。
- [x] 图 1/4 标“示意”；正文有效读数已回填，旧单类 batch 读数已标作废；图 2 是静态地图；图 3 是 Mermaid。

## 文档同步

- [x] `book/_quarto.yml` 加本章。
- [x] `DEPENDENCIES.md` 加“第 40 章”行，覆盖到第 4 章。
- [x] `GLOSSARY.md` 加本章术语。
- [x] `STYLE.md` 补 `ch40` 路径示例。
- [x] `review-record/chl04.md`、`code/shiguang/foundation/ch40/review-record.md`。
- [x] `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未加本章。
- [ ] G1 在 Quarto 渲染/悬空引用核对完成前不签通过；当前只做静态核对。
