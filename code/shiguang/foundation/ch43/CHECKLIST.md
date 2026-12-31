# 第 43 章自检清单（CHECKLIST）

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：内容评审已通过。**L2 工程门由调度方本机实跑通过（2026-12-14）**：`ruff`/`format`/`compileall`/`pytest` 全通；CI 与 `quarto` 未验证。
> 本轮 pytest 23 passed / 10 skipped，ruff check/format 通过；NER val/test F1 已回填。

## G1 结构

- [x] 章号/标题/路径：`book/foundation-lower/07-sequence-models-nlp.qmd`；
  H1 `# 第 7 章 序列模型与 NLP 核心任务 {.unnumbered}`。
- [x] 8 个编号 H2 + 1 个 unnumbered 章末块。
- [x] 前置、L1/L2/L3、问题链、下一章问题齐全。
- [x] 跨章引用无悬空章号（人工核对）。
- [x] `DEPENDENCIES.md`/`GLOSSARY.md`/`STYLE.md` 同步；`book/_quarto.yml` 加本章预览。

## G2 代码

- [x] 代码目录完整：`data.py`/`model.py`/`train.py`/`tasks.py`/`main.py`/
  `practice.py`/`tests/`/`make_figures.py`。
- [x] `requirements.txt` 固定 CPU wheel 与版本。
- [x] `python main.py inspect` 实跑（主编本机）：vocab=109、长度 28/35.0/43。
- [x] `python main.py train --model rnn/lstm` 实跑（主编本机）：val 1.0000。
- [x] `python main.py train --model rnn --no-mask` 实跑（主编本机）：val 1.0000，饱和。
- [x] `python main.py mask` 固定张量：masked `2.0000` vs no-mask `4.3333`（按定义核对）。
- [x] `python main.py grad --lengths 20,50,100,200` 实跑（本轮）：读数见命令输出。
- [x] `python main.py ner --shift 0`：val F1=1.0000；`--shift 1`：val F1=0.2000（本轮实测）。
- [x] `python main.py ner --shift 0 --test`：test F1=1.0000（只读一次 test，本轮实测）。
- [x] `python main.py summary --scorer both` 实跑：240 篇 lead F1 0.2120、keyword 0.9015。
- [x] `python main.py smoke` 实跑（本轮）：PASS。
- [x] `pytest`：23 passed / 10 skipped（本轮）。
- [x] `ruff check` / `ruff format --check`：通过（本轮）。
- [x] `python -m compileall`：2026-12-14 调度方本机实跑，退出码 0。

## G3 事实

- [x] 手写 RNN `params=7523`、LSTM `params=19379`、`vocab=109`（主编本机实测）。
- [x] RNN/LSTM 参数量公式与 `nn.RNN`/`nn.LSTM` 文档口径一致（人工核对）。
- [x] `nn.LSTM` 返回 `(output, (h_n, c_n))`；`batch_first=True` 时
  `output` 为 `(B,T,H)`。
- [x] `CrossEntropyLoss(ignore_index=-100)`；NER pad 不用 0。
- [x] `nn.Embedding(padding_idx=0)` 只作查表；预训练向量回链第 9/17 章。
- [x] `clip_grad_norm_` 在 `backward()` 后、`step()` 前。
- [ ] 官方文档链接逐条联网复核：未验证（写作时按已知 API 口径）。

## G4 教学

- [x] 核心概念簇 3 个：序列表示/循环网络与门控/NLP 任务形态。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过。
- [x] 无“显然/易得/众所周知”（起草时检查）。
- [x] 必做/选做/挑战三档；必做与挑战不重复。
- [x] 三遍法：直觉（图/类比）→代码（手写 cell）→原理/边界（BPTT/门控）。

## G5 一致

- [x] 三类意图、实体类型、字段名与 `DATA_NOTES.md` 一致。
- [x] 命令名与 `main.py` 子命令一致。
- [x] 图号/表号/代码路径一致（人工核对）。
- [ ] 与第 42 章术语/风格逐段对照：起草后复核。

## G6 工程

- [x] README 有安装、命令、数据边界、未验证项。
- [x] `DATA_NOTES.md`/`CHECKLIST.md`/`review-record.md` 有。
- [x] `pyproject.toml` 含 `[project]` 元数据、ruff 配置与 pytest 配置；依赖走 `requirements.txt`。
- [ ] CI 工作流实跑：未验证。
- [ ] README 5 分钟从零跑通：未验证。

## G7 时效/算力

- [x] 原理层/工具层标注；工具层给官方链接。
- [x] CPU-only；无 GPU/API/联网。
- [x] 降级路线：`grad --lengths` 可缩短；训练 epoch/batch 可调。
- [x] 不写死价格/榜单/公司名单。

## G8 AI 审查

- [x] `review-record.md` 记录意图、改动、未验证项、残余风险。
- [x] 关键假设已由调度方工程门验证（ruff/format/compileall/pytest）。
- [x] 未把推算输出写成实测；CI/quarto 未跑项以 RUNS/CI 记录为准。

## L2 结论

- **L2 工程门由调度方本机实跑通过（2026-12-14）**：`ruff check`、`ruff format --check`（17 files）、`python -m compileall -q .`（退出码 0）、`pytest` 全过；CI 与 `quarto` 见 RUNS/CI 记录（2026-12-23 核验）。

## 发布前待办

1. 训练、摘要、NER、grad、smoke 读数已回填；无需重复补。
2. `compileall` 已跑（退出码 0），保留证据；CI 见 RUNS/CI 记录（2026-12-23 核验） `ruff check`/`format`/pytest。
3. 渲染 `quarto render book`，浅色/深色各看一次图 7.1–7.4。
4. 同步 `DEPENDENCIES.md`/`GLOSSARY.md`/`STYLE.md`（已完成，复核即可）。
5. 补 review record 的 G1–G8 结论；CI/quarto 见 RUNS/CI 记录（2026-12-23 核验）。
