# 第 7 章代码审查记录（review record）

> 状态：内容评审通过；L2 工程门由调度方本机实跑通过（2026-12-14），CI/quarto 未验证。
> 训练/摘要读数由主编本机实测回填；本轮 pytest 23 passed/10 skipped，
> ruff check/format 通过，smoke PASS，grad 已执行（读数见输出）。本文记录
> 意图、改动、已验证/未验证项与残余风险，不把推算输出写成实测。

## 1. 意图

用一套运行时合成的客服工单，把第 7 章的序列表示、RNN/LSTM、分类/NER/
摘要串成可运行的最小闭环；CPU-only、无 API key、无预训练模型。

## 2. 改动

- `data.py`：合成工单、三类意图、BIO span、60/20/20 切分、字符级词表、
  `pad_batch`、240 篇摘要文档。
- `model.py`：手写 `ManualRNNEncoder`、`ManualRNNClassifier`、
  `LSTMClassifier`、`RNNTagger`、`manual_rnn_cell`、`masked_mean`。
- `train.py`：分类器/tagger 训练与评估、macro-F1、长度分桶、
  span micro P/R/F1、梯度范数诊断。
- `tasks.py`：BIO 解码（孤儿 I- 固定规则）、span micro P/R/F1、
  抽取式摘要、字符级 LCS 的 ROUGE-L。
- `main.py`：`inspect`/`train`/`grad`/`ner`/`summary`/`smoke`/`mask`。
- `practice.py`：必做 TODO 1、1b、2–7 + L3 TODO 8–9。
- `tests/`：数据、模型、任务、训练 smoke、练习 skip。
- `make_figures.py`：图 7.1–7.3 的 light/dark SVG；图 7.4 为正文 Mermaid。

## 3. 已运行命令

- 主编本机实测（本轮提供）：`vocab=109`、长度 `28/35.0/43`、手写 RNN
  `params=7523`、LSTM `params=19379`；`train --model rnn/lstm` 与
  `train --model rnn --no-mask` 的 val/test accuracy 均为 1.0000；
  `bucket_thresholds=(33,36)`；`summary --scorer both` 240 篇汇总
  lead F1=0.2120、keyword F1=0.9015；NER `--shift 0` val F1=1.0000、
  `--shift 1` val F1=0.2000、`--shift 0 --test` test F1=1.0000。
- 本轮 `pytest`：23 passed / 10 skipped；`ruff check` 与
  `ruff format --check` 通过。
- 本环境未执行 `quarto`；`compileall` 由调度方 2026-12-14 本机实跑，退出码 0；pytest/ruff/grad/smoke/NER 的读数为主编本机执行记录。

## 4. 已验证（静态/结构）

- 切分大小：720 条、432/144/144；每类 144/48/48。
- 形状：`ids/mask (B,T)`、`embedding (B,T,D)`、`hidden (B,T,H)`、
  `logits (B,3)`、`tagger logits (B,T,7)`。
- 参数量：vocab=109；手写 RNN 7,523；LSTM 19,379；LSTM 更大。
- BIO/长度桶：改为按 val 长度三分位切桶，实测 `(33,36)`，`short` 不再为空。
- BIO：实体 span 由模板插入，边界不与订单号/商品/时间重叠。
- 无真实数据/个人信息/第三方依赖（除 torch/pytest/ruff）。

## 5. 未验证（必须在本机复跑）

- `inspect`/`train`/`summary`/`ner` 的读数已由主编实测提供；`grad`/
  `smoke` 本轮已执行（grad 读数见命令输出，smoke PASS）。
- `python -m compileall -q .`：2026-12-14 由调度方本机实跑，退出码 0；CI 未实跑；quarto 未渲染。
- `grad` 在长度 20/50/100/200 上的梯度范数；RNN 分支已去掉外层 tanh。
- `mask` 固定张量输出（2.0000/4.3333）已按定义核对。
- macOS/Linux 未验证；`torch==2.15.0+cpu` 是 requirements 的复现锁定版本。

## 6. G1–G8 自检

| 门 | 状态 | 说明 |
|---|---|---|
| G1 结构 | 通过（静态） | 章/代码/图路径一致；DEPENDENCIES/GLOSSARY/STYLE 已同步 |
| G2 代码 | 通过（工程门） | pytest/ruff/grad/smoke 通过；compileall 由调度方实跑，退出码 0 |
| G3 事实 | 部分 | API 口径人工核对；未联网逐条复核 |
| G4 教学 | 通过（静态） | 3 概念簇；L1→L2→L3；无“显然” |
| G5 一致 | 通过（静态） | 意图/实体/命令/路径一致 |
| G6 工程 | 通过（本地工程门） | pytest/ruff/format/compileall 由调度方实跑；CI/quarto 待调度方 |
| G7 时效/算力 | 通过 | CPU-only；工具层标注；降级路线有 |
| G8 AI 审查 | 通过（工程门） | 本记录有；compileall 已跑；CI/quarto 待调度方 |

## 7. 残余风险

- 合成模板规律强，模型可能靠请求短语/位置取巧；高准确率不能推广。
- 手写 RNN 的 `w_x/w_h` 转置与 `nn.RNNCell` 的权重布局需在测试中对照；
  若不一致，`manual_cell_matches` 会失败。
- `nn.LSTM` 对 padding 仍会更新状态；本章用 mask pooling 规避，未使用
  `pack_padded_sequence`。
- ROUGE-L 是字符级 LCS 教学口径，单参考、抽取式上限，不与工具包数值
  直接可比。
- 若 `train`/`ner` 默认配置下读数饱和，需要按 `DATA_NOTES.md` 调整模板
  难度；不得为读数好看而改标签或泄漏 test。

## 8. 下一步

1. `compileall` 已跑（退出码 0），保留证据；CI 待调度方实跑 `ruff check`/`format`/pytest。
2. 渲染并检查图 7.1–7.4 双主题。
3. 更新 G1–G8 与发布前待办。
