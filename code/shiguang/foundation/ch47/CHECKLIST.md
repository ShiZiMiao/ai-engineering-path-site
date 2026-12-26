# 第 47 章 P2 检查清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：**内容评审通过；工程门已由调度方本机实跑（2026-12-14，CPU）**；渲染与 CI 见 RUNS/CI 记录（2026-12-23 核验）。

## 数据

- [x] 合成语料生成器固定 `seed=2041`；不真实抓取；无真实 PII。
- [x] 许可过滤：`unknown_source` 1,200 条被丢弃。
- [x] 清洗：空/短/PII 600 条被丢弃；HTML/空白/品类别名被规范化。
- [x] 精确去重 600 条、近重复 1,200 条（12.5%，阈值 0.9，`near_of` 标记对）；去重先于切分。
- [x] split 80/10/10 = 6,720/840/840；tokenizer 只在 train 上训练。
- [x] 一条样本一条记录；128 token 截断/pad；不跨记录拼接。
- [x] `--leaky-split` 先切分后各自去重，仅用于 §4 对照；默认 clean。
- [x] 数据卡 `DATA_CARD.md` 六项齐全；许可证口径“待确认 / 教学示例”。

## 模型与训练

- [x] 10M 配置：vocab 4,096、d_model 352、6 层、8 头、d_ff 1,408、context 128、tied embedding。
- [x] 默认位置编码 `pos_emb="learned"`（约 +45k）；正弦 PE 为可选替换，需改 config 重算参数。
- [x] AdamW、warmup/cosine、grad clip、dropout；seed/config/checkpoint。
- [x] `run.json`/`metrics.csv`/`RUNS.md` 记录口径。
- [x] L1 100–150 步、L2 800 步实跑：本机实跑（800 步 train 0.8714 / val 0.8855 / ppl 2.42）。
- [x] `python main.py smoke`：本机 PASS（params=118016，val_loss 5.2174）。
- [x] `pytest`：本机全过（16 passed）。
- [x] `ruff check .` / `ruff format --check .`：本机通过（25 files）。
- [x] `python -m compileall -q .`：本机通过（退出码 0）。

## 评测与交付

- [x] `EVAL.md`：loss/ppl、固定 prompt、配置对比、过拟合、失败类型。
- [x] `FAILURES.md`：构造示例，明确不是真实模型输出。
- [x] `MODEL_CARD.md`：架构/参数/tokenizer/数据/配置/评测/用途/不适用/限制/许可/复现/引用。
- [x] 许可证 `license` 字段 `待确认`；备注“教学示例；复用前请向作者确认；仓库暂无开源许可证”。
- [ ] 本机复跑读数回填：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `python main.py cards`：见 RUNS/CI 记录（2026-12-23 核验）。

## 发布

- [x] `_quarto.yml` 登记本章。
- [ ] 整书 `quarto render` 与 Mermaid 视觉检查：见 RUNS/CI 记录（2026-12-23 核验）。
- [x] `_quarto-publish.yml`/`published.txt`：本章未发布，不动。
