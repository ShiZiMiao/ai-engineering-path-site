# 第 45 章自检清单（CHECKLIST）

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：**主编审核与读者试读通过；内容冻结**。工程门（`pytest`/`ruff`/
> `compileall`/`quarto`/CI）与 HF 联网示例见 RUNS/CI 记录（2026-12-23 核验）；以下“静态”指人工
> 核对，不是运行结果；未跑项以 RUNS/CI 记录为准，不写成通过。

## G1 结构

- [x] 章号/标题/路径：`book/foundation-lower/09-tokenizer-embedding-huggingface.qmd`；
  H1 `# 第 9 章 Tokenizer、Embedding 与 HuggingFace {.unnumbered}`。
- [x] 7 个编号 H2 + 1 个 unnumbered 章末块。
- [x] 正文 CJK 约 8,283（grep 统计，含章首 blockquote；正文口径以主编复核为准）。
- [x] 前置、L1/L2/L3、问题链、下一章问题齐全。
- [x] 跨章引用人工核对；无悬空章号。
- [x] `_quarto.yml` 已在 `08-attention-transformer.qmd` 后加入本章。
- [x] `part-5.qmd` 已点名第 9 章，无需改。
- [x] `GLOSSARY.md`/`DEPENDENCIES.md`/`STYLE.md` 已同步本章条目。
- [x] `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未加本章。

## G2 代码

- [x] 代码目录完整：`data.py`/`bpe.py`/`embedding.py`/`hf_demo.py`/
  `main.py`/`practice.py`/`tests/`/`make_figures.py`。
- [x] `requirements.txt` 锁定直接 import 的 `transformers`/`huggingface_hub`，
  以及影响 token 化/权重加载的 `tokenizers`/`safetensors`；torch 沿用
  `2.15.0+cpu` 与 `--extra-index-url`。
- [x] 数据生成器复制第 43 章工单模板，seed 707 + 子集 seed 717；标题 seed 909；不跨章 import。
- [x] `embed` 不 import `transformers`；`compare`/`hf` 在函数内 lazy import。
- [ ] `python main.py bpe` 实跑：待调度方复跑；读数已回填 `chars=141`、
  `vocab=300`、`merges=155`；BPE token 7/74/28/10。
- [ ] `python main.py encode ...` / `count` / `embed` / `smoke`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `pytest -m "not network"`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `ruff check` / `ruff format --check` / `compileall`：见 RUNS/CI 记录（2026-12-23 核验）。
- [x] `hf_demo.run()` 返回失败段数；`main.py hf` 在任一段失败时退出码非 0；
  静态核对，实跑待调度方。
- [x] `hf --local-files-only` 时 `license_summary` 跳过 `model_info`，需直接看
  本地 README/LICENSE；静态核对，实跑待调度方。
- [ ] `python main.py compare` / `hf`：待调度方联网实跑；review record 记
  model ID/revision/license/文件与大小/命令与输出。

## G3 事实

- [x] BPE 手算表：初始 12 个 token（4 special + 7 字符 + `</w>`），4 轮后 16；
  正文、表 9.2 与 `test_first_merges_on_tiny_corpus` 已按 `</w>` 作为独立符号的
  语义对齐（`盘+</w>`、`键+盘</w>`、`机+械`、`机械+键盘</w>`）；测试实跑待调度方。
- [x] 字符数：26/73/27/11；非空格 20/64/21/10（人工计数）。
- [x] `nn.Embedding(12, 8)` 参数量 96；`padding_idx=0` 行全 0。
- [x] 手写 BPE 只保证本章单空格语料可逆；正文写明多空格/规范化不保证。
- [x] 许可证只做阅读练习；不写榜单/排名/价格；不构成法律意见。
- [x] 模型 ID 只作写作时例子；Qwen 只取 tokenizer，不下载 0.5B 权重。
- [ ] `transformers`/`huggingface_hub` API 与模型卡链接逐条联网复核：未验证。
- [ ] Qwen/GPT-2/tiny BERT 的 token 数、参数量、许可证：见 RUNS/CI 记录（2026-12-23 核验）/核对。

## G4 教学

- [x] 核心概念簇 3 个：子词与 BPE（§1–§3）、嵌入与上下文表示（§4–§5）、
  模型资产与选型（§6）。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过，不影响第 46 章。
- [x] 三遍法：直觉（图/类比）→代码（手写 BPE/查表/HF 最小闭环）→原理/边界。
- [x] 必做/选做/挑战三档；必做与挑战不重复。
- [x] 无“显然/易得/众所周知”（起草时 grep）。

## G5 一致

- [x] 术语统一：token/tokenizer/子词/BPE/embedding/模型卡/许可证；正文统一
  `HuggingFace`，首次给 <https://huggingface.co>。
- [x] 案例一致：标题/工单为教学构造；型号池 K87/K104/TWS-1/TWS-2/MECH-87/
  MECH-104；不含 M350/SP-01；不新增 case bible §6.x。
- [x] 代码路径/命令/图号/表号一致：`code/shiguang/foundation/ch45/`、
  `book/assets/images/ch45/`、表 9.1–9.5、图 9.1–9.5。
- [x] 表格压成段落后无“上表/第一行”悬空指代（人工核对）。

## G6 工程

- [x] README 写实际安装命令、命令与预期输出、网络降级、工程门。
- [x] `pyproject.toml` 注册 `network` marker；CI 跑 `pytest -m "not network"`。
- [ ] ruff/format/compileall/pytest/CI：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `quarto render book` 与浅色/深色图、Mermaid 视觉检查：见 RUNS/CI 记录（2026-12-23 核验）。

## G7 时效/算力

- [x] 原理层/工具层标注；官方链接给入口，不写死版本。
- [x] L1 不下载模型/不访问 Hub（仍需安装 PyTorch 等依赖）；L2 首次下载 tokenizer/tiny 模型，大小按本机实测回填；无 GPU/API key。
- [x] 网络降级：官方 Hub、`HF_ENDPOINT` 机制、`local_files_only`/本地目录；
  不写死镜像域名，不写 ModelScope。

## G8 AI 审查

- [x] `review-record/chl09.md` 与 `code/shiguang/foundation/ch45/review-record.md`
  已写；结论一致。
- [x] 未把静态核对写成运行通过；未跑项标“见 RUNS/CI 记录或标“未验证””。
- [ ] 调度方复跑核对已回填读数与命令输出。
