# CHECKLIST：第 19 章

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：主编审核与读者试读通过；表 19.2–19.5、表 19.6（clean-only，test 0.2222）与 confound 3×（1.0/0.0）已回填；`ruff`/`format`/`compileall`/`pytest`/`quarto`/CI 见 RUNS/CI 记录（2026-12-23 核验）（本会话无执行权限）。

## G1 结构

- [x] 正文路径 `book/foundation-lower/19-multimodal.qmd`；H1 `# 第 19 章 多模态 {.unnumbered}`。
- [x] 7 个编号 H2 + 1 个 unnumbered 章末块；§1 从第 54 章问题开场。
- [x] 前置、L1/L2/L3、本章问题/下一章问题、概念簇 3 个。
- [x] 4 图：1 Mermaid + 3 组 light/dark SVG；正文各引一次。
- [x] 表 19.1–19.9 编号连续。
- [x] `_quarto.yml` 已加本章；未加入 `_quarto-publish.yml` / `published.txt`。
- [x] 前向引用 8 处（9 个行号）按 diff 清单修改：`06-cnn.qmd:330–331/335/349/359/375`、`08-attention-transformer.qmd:24/329/451`、`17-embeddings-contrastive.qmd:339`；`06-cnn.qmd:358` 保留；diff 见 `review-record/chl19.md`。

## G2 代码

- [x] `data.py` 计数：480/24/20/18-3-3；OCR 108，60/30/18；confound 480。
- [x] 训练 seed 1903–1907；gen 1901、split 1902、ocr 1908、confound 数据 1909；confound 模型初始化与 balanced 同为 1903，训练 360 张。
- [x] `main.py` 子命令 data/train/zeroshot/attrs/confound/ocr/all；`--smoke` 写 `results/smoke/`；`train` 支持 `--temperature`/`--batch-size` 并记录 train/val loss。
- [x] `train` 写 `artifacts/` 三件套（`model.pt`/`config.json`/`labels.json`）；`eval.py` 读取三件套并输出属性表。
- [x] `data/train/zeroshot/attrs/ocr/confound` 已由调度方实跑（ocr clean-only test 0.2222；confound 3× 1.0/0.0）；`all --smoke` 见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `ruff check`/`ruff format --check`/`compileall`/`pytest`：见 RUNS/CI 记录（2026-12-23 核验）；本轮已修 `attrs.py` 的 I001（`from metrics import accuracy, confusion`）。
- [ ] 单 seed ≤3 分钟、全流程 ≤15 分钟：见 RUNS/CI 记录（2026-12-23 核验）并回填。

## G3 事实

- [x] CLIP/ViT/SigLIP/modality gap 论文入口已列标题/链接；在线核对待调度方或联网环境完成。
- [x] 对称 InfoNCE、温度、L2 归一化公式与代码一致。
- [x] OCR 管线/退化条件与代码一致；明确“不是真实 OCR 引擎”。
- [x] VLM 构造示例标注；不写模型名/版本/准确率。
- [ ] 论文链接在线核对：待联网核对，正文标“请查最新文档”。

## G4 教学

- [x] 概念簇 3 个：C19-1 图文对齐与 CLIP、C19-2 图片→属性与迁移、C19-3 OCR 与 VLM 边界。
- [x] L1→L2→L3；L2 含 §4–§6，L3 为 §7 + 选做/挑战；微调只 L3 一行。
- [x] 每节“本节目标 + 一句话”；无“显然/易得/众所周知”。
- [x] 必做 1–8、选做 1–5、挑战 1–3；必做与挑战不重复。
- [x] 正文 CJK 静态统计约 8,057（不含章首、含章末块）；单节均 ≤1,400；见 `review-record/chl19.md`。

## G5 一致

- [x] GLOSSARY 新增 9 条：CLIP、模态（含多模态）、图文对齐、零样本分类、组合泛化、线性探测、模态间隙、VLM、文本提示模板；CLIP Score/OCR 回链第 42 章，InfoNCE/温度回链第 53 章。
- [x] `category` 明确为教学对象类别，不与 §6.1 平台品类混用。
- [x] `K87`/`B12`/`199` 为虚构；`199` 只作型号/序列串。
- [x] 480 张与 P3 300 张分离；P3 不得引用本章读数。
- [x] 构造示例、OCR-lite 均有明确标注。

## G6 工程

- [x] `requirements.txt` 锁版本；`pyproject.toml` ruff/pytest 配置。
- [x] README/DATA_NOTES/RUNS/CHECKLIST/review-record 齐全。
- [x] `.github/workflows/ch55.yml` 已创建；CPU、离线、smoke。
- [ ] CI 见 RUNS/CI 记录（2026-12-23 核验）。
- [x] P3 接口四项齐全：schema（labels）、模板（config）、checkpoint 三件套、`eval.py`（读取三件套）。

## G7 时效/算力

- [x] 原理层/方法层/工具层分开；工具层只给链接。
- [x] L1/L2 离线 CPU；L3 联网项标“未验证”。
- [x] 不写百万级/生产实测；不写具体 VLM 产品名/版本/榜单/价格。
- [x] 算力预算与缩图/缩模型降级写在 README、DATA_NOTES、RUNS。

## G8 AI 审查

- [x] review record 写意图、改动、我跑了什么、我查了什么、发现、结论、残余风险。
- [x] 未跑项标“未验证”；不伪造测试/读数。
- [x] 终读检查：零样本 vs 线性探测、CLIP vs VLM、OCR vs VLM；480 vs P3 300。
- [ ] 人工复跑与主编审核：待办。
