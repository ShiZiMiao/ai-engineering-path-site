# 第 41 章自检清单

> 勾选规则：`[x]` = 已静态核对，或已有书中复跑读数；`[ ]` = 未执行/未验证，
> 不因“应该能过”而勾选。ruff/pytest/Quarto/CI 未跑就保持未勾选。

## 结构与教学

- [x] 8 个编号 H2 + 1 个 unnumbered 章末块；没有第 9 节。
- [x] 章首含前置、设备、读法、目标、产出物、本章问题、下一章问题。
- [x] 折叠 callout 含时效/分册/概念预算/层级/工具层/工程门/写法/数据边界/算力与验证。
- [x] 概念簇 3 个：C05-1 泛化差距与正则化、C05-2 归一化与激活、C05-3 优化器与学习率调度。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过；没有把 L3 塞进 L1。
- [x] 每节先问题/直觉，再代码/公式，再边界；没有“显然/易得/众所周知”。
- [x] §5 激活为独立节，归 C05-2；表 5.4 给结论，`activation` 命令输出 `dead_unit_ratio`；三档未单独复跑。
- [x] §2 早停写 patience、深拷贝 restore、只看 val、与 weight decay/Dropout 分工；第 31 章只回链一句。
- [x] 第 27/29/30 章只以回链句出现；标准化只在 `data.py` 一句。
- [x] 消融写“固定切分 + 多 seed”，没有写成 CV/Grid Search。

## 代码

- [x] 章节代码只落在 `code/shiguang/foundation/ch41/`；没有写到别的册。
- [x] `model.py` 的块顺序是 Linear → Norm → Activation → Dropout。
- [x] `norm.py` 手写 LayerNorm/RMSNorm，并与 PyTorch 对照。
- [x] `optim.py` 的 param groups 排除 bias/norm；AdamW 与 Adam 分开。
- [x] `train.py` 的早停只监控 val，restore best 用深拷贝。
- [x] `ablation.py` 固定数据/切分，只改一个因素，多 seed 汇总。
- [x] `ruff check .`、`ruff format --check .` 通过（主编复核）。
- [x] `python -m pytest -q` 通过：33 passed、8 skipped（练习 TODO）。
- [x] `baseline`/`regularize`/`norm --kind bn/ln`/`optimizer --kind sgd/adam/adamw`/`schedule`/`clip`/`ablation`/`smoke` 已复跑；`momentum`、`norm --kind rms`、`activation` 三档未单独复跑。

## 数据与事实

- [x] 合成数据标“不是拾光集市平台数据，不对应真实字段”；不写入案例圣经。
- [x] 正文读数已用本机复跑回填；没有编造数字。
- [x] `pytest` 是软件测试；val loss/acc 不是模型能力评测。
- [x] 不写 GPU/AMP/分布式结论；本章 CPU-only。
- [x] 不写就业承诺；不把 AdamW/BN 写成万能配方。
- [x] `nn.RMSNorm` 在 PyTorch 2.15.0+cpu 可用；代码仍有手写 RMSNorm 兜底。

## 图与渲染

- [x] 图 5.1–5.3 为 light/dark 成对；图 5.4 是正文 Mermaid。
- [x] 图路径为 `../assets/images/ch41/`，文件名 `fig-05-K-*`。
- [x] 图 5.1/5.3 的图注写明“本机短跑/示意”，没有当实测。
- [x] 图 5.1/5.3 为示意；图 5.3 light/dark SVG 标题已改为“左为三种调度曲线”；重画用 `make_figures.py`（本会话未执行，建议复跑确认）。
- [ ] Mermaid 未渲染；未查 `mermaid-js/flowchart-v2/SVG`；未做双主题目检。

## 文档同步

- [x] `book/_quarto.yml` 已加本章（预览）。
- [x] `DEPENDENCIES.md` 已加“第 41 章”行，覆盖到第 5 章。
- [x] `GLOSSARY.md` 已更新 BN 词条、加本章术语。
- [x] `STYLE.md` 已补 `ch41` 示例。
- [x] `review-record/chl05.md` 已写 G1–G8、复跑读数与跨章修订记录。
- [ ] `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未改（审核通过后再改）。
- [x] E5 §4 跨册表已补“第 41 章”。

## G1–G8

| 门 | 结论 | 说明 |
|---|---|---|
| G1 结构 | 静态通过 | 8 节 + 章末；跨章引用静态核对；Quarto 未渲染 |
| G2 代码 | 通过（主编/试读复核） | ruff/format 通过、pytest 33 passed、8 skipped、smoke PASS；本会话未复跑 |
| G3 事实 | 通过（本机复核） | 读数已回填；`nn.RMSNorm` 可用；裁剪公式补 `min(1, ...)` |
| G4 教学 | 静态通过 | 3 个概念簇；L1→L2→L3；必做 1–2 为 L1、3–6 为 L2 |
| G5 一致 | 静态通过 | 16 维口径统一；基础上第 28/29/30 章回链已修 |
| G6 工程 | 通过（主编复核） | requirements 锁版本并含 torch CPU；pyproject 不声明 torch，README 明确唯一入口；CI 配置存在但未实跑 |
| G7 时效/算力 | 通过 | 工具层链接已补；章末主流做法声明；CPU-only |
| G8 AI 审查 | 有记录 | review-record 记录未运行项与残余风险 |
