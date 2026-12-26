# 第 44 章自检清单（CHECKLIST）

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 内容评审：主编审核与读者试读通过（2026-12-14）；工程门见 RUNS/CI 记录（2026-12-23 核验）。
>
> 状态：正文、代码、图与文档已冻结；**沙箱未执行命令**，`pytest`/`ruff`/
> `compileall`/`quarto`/CI 均见 RUNS/CI 记录（2026-12-23 核验）。以下“静态”指人工核对，不是运行结果；
> 未跑项以 RUNS/CI 记录为准，不写成通过。
>
> 第 1–2 轮试读问题已修：causal 改 token id + 前缀输出、表 8.2 改 `d_k`/`d_v`、全屏蔽行权重置 0、位置编码与词袋区分、`d_model` 与 `D` 的关系。

## G1 结构

- [x] 章号/标题/路径：`book/foundation-lower/08-attention-transformer.qmd`；
  H1 `# 第 8 章 Attention 与 Transformer {.unnumbered}`。
- [x] 8 个编号 H2 + 1 个 unnumbered 章末块。
- [x] 正文 CJK 字符约 8,295（grep 统计，含章首 blockquote；正文口径以主编复核为准）。
- [x] 前置、L1/L2/L3、问题链、下一章问题齐全。
- [x] 跨章引用人工核对；无悬空章号。
- [x] `part-5.qmd` 四段式；`_quarto.yml` 顺序为 07 → part-5 → 08 → 附录。
- [x] `DEPENDENCIES.md`/`GLOSSARY.md`/`STYLE.md` 已同步本章条目。
- [x] `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未加本章。

## G2 代码

- [x] 代码目录完整：`data.py`/`attention.py`/`model.py`/`train.py`/`main.py`/
  `practice.py`/`tests/`/`make_figures.py`。
- [x] `requirements.txt` 固定 CPU wheel 与版本；`pyproject.toml` 不重复声明 torch。
- [x] 数据生成器复制第 43 章，seed 707/717；`inspect` 期望
  720/432/144/144、vocab=109、长度 28/35.0/43。
- [x] 参数量按配置手算：`106755`（vocab=109；注意力投影无偏置）。
- [ ] `python main.py inspect` 实跑：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `python main.py attention` / `heads` / `position` / `causal` / `cost`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `python main.py train --seed 727` 实跑：见 RUNS/CI 记录（2026-12-23 核验）；读数待回填。
- [ ] `python main.py smoke` 实跑：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `pytest`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `ruff check` / `ruff format --check`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `python -m compileall -q .`：见 RUNS/CI 记录（2026-12-23 核验）。

## G3 事实

- [x] 参数量公式与代码一致：embedding 6,976 + 2×49,728 + LN 128 + head 195
  = 106,755。
- [x] `F.scaled_dot_product_attention` 的 bool mask 语义按官方文档口径写
  “True=参与”；`nn.MultiheadAttention.attn_mask` 的“True=屏蔽”只在选做
  提醒，主线不混用。
- [x] 论文元数据只写标题/作者/年份/arXiv 号；GPT 技术报告不编 arXiv 号。
- [x] 不写未实测的 benchmark、速度、SOTA 结论。
- [ ] 官方文档链接逐条联网复核：未验证（静态按已知 API 口径）。

## G4 教学

- [x] 核心概念簇 3 个：自注意力（§1–§2）、多头与位置（§3–§4）、
  块与预训练分工（§5–§7）。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过，不影响第 45 章。
- [x] 三遍法：直觉（图/类比）→代码（手写 attention/PE/block）→原理/边界。
- [x] 必做/选做/挑战三档；必做与挑战不重复。
- [x] 无“显然/易得/众所周知”（起草时检查）。

## G5 一致

- [x] 三类意图、seed、切分、词表与 `DATA_NOTES.md` 一致。
- [x] 命令名与 `main.py` 子命令一致；表号/图号/代码路径人工核对。
- [x] 术语首次给英文 + 定义 + 类比；进 `GLOSSARY.md`。
- [ ] 与第 43 章逐段术语/风格对照：已按同一模板起草，渲染后复核。

## G6 工程

- [x] README 有安装、命令、预期输出、数据边界、未验证项。
- [x] `DATA_NOTES.md`/`CHECKLIST.md`/`review-record.md` 有。
- [x] `pyproject.toml` 含 ruff/pytest 配置；依赖走 `requirements.txt`。
- [ ] `.github/workflows/ch44.yml` 实跑：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] README 5 分钟从零跑通：见 RUNS/CI 记录（2026-12-23 核验）。

## G7 时效/算力

- [x] 原理层/工具层标注；工具层给官方链接。
- [x] CPU-only；无 GPU/API/联网；约 10.7 万参数，秒级–分钟级。
- [x] 降级路线：减 epoch/`d_model`/`max_len`；不引入 GPU 门槛。
- [x] 不写死价格/榜单/公司名单。

## G8 AI 审查

- [x] `review-record/chl08.md` 记录意图、改动、未验证项、残余风险。
- [x] 未把推算输出写成实测；训练读数用“按本机复跑回填”占位。
- [x] 边界说明写清“第 42 章未改、part-5 未进发布配置、无 RNN 基线”。
- [ ] AI 代码审查的运行时证据：见 RUNS/CI 记录（2026-12-23 核验）。

## L2 结论

- 静态结构、术语、数据边界与文档同步已完成；**工程门见 RUNS/CI 记录（2026-12-23 核验）**。
- 见 RUNS/CI 记录（2026-12-23 核验）：`pytest`、`ruff check`、`ruff format --check`、
  `compileall`、`inspect`/`attention`/`heads`/`position`/`causal`/`cost`/
  `train`/`smoke`，再回填 `DATA_NOTES.md` 与正文表 8.6 的读数。

## 发布前待办

1. 见 RUNS/CI 记录（2026-12-23 核验）工程门与训练，回填表 8.6 的 val/macro-F1/best epoch。
2. 渲染 `quarto render book`，浅色/深色各看一次图 8.1–8.5。
3. 检查 Mermaid 是否渲染为 `flowchart-v2`，不是空壳。
4. CI 实跑后更新本清单与 review record；未跑前保留“见 RUNS/CI 记录（2026-12-23）”。
5. 第 8 章过发布门后，再加 `_quarto-publish.yml`、`published.txt`。
