# 第 46 章自检清单（CHECKLIST）

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：**主编审核与读者试读通过；内容冻结**。工程门（`pytest`/`ruff`/`compileall`/
> `quarto`/CI）与训练读数见 RUNS/CI 记录（2026-12-23 核验）；以下“静态”指人工核对，不是运行结果；
> 未跑项标“未验证/待本机回填”，不写成通过。

## G1 结构

- [x] 章号/标题/路径：`book/foundation-lower/10-pretraining-scaling-law.qmd`；
  H1 `# 第 10 章 预训练与 Scaling Law {.unnumbered}`。
- [x] 7 个编号 H2 + 1 个 unnumbered 章末块（`## 本章练习与验收`）。
- [x] 正文 CJK 8,297（`grep -o '[一-龥]' | wc -l` 静态统计；正文口径以主编复核为准）。
- [x] 前置、L1/L2/L3、问题链、下一章问题齐全。
- [x] train 用正常模板；val/test 用内容级 held-out 模板，token 3-gram 设计目标为 0（字符级约 52%）；文档按文本去重。
- [x] 表 10.7 给出 clean/leak 注入清单（0/80 条），L2 不依赖未回填 loss。
- [x] 跨章引用人工核对；第 10/11/12/13/14/15/16/17/18/22 章与 C 第 7/8/9/10/12 章均在本册/方向册存在。
- [x] `book/_quarto.yml` 已在 `09-tokenizer-embedding-huggingface.qmd` 后加入本章。
- [x] `part-5.qmd` 已点名第 10 章，无需改。
- [x] `GLOSSARY.md`/`DEPENDENCIES.md`/`STYLE.md` 已同步本章条目。
- [x] `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未加本章。

## G2 代码

- [x] 代码目录完整：`data.py`/`lm.py`/`experiments.py`/`moe.py`/`main.py`/
  `practice.py`/`tests/`/`make_figures.py`。
- [x] `requirements.txt` 锁定 `torch==2.15.0+cpu`、`pytest==9.2.0`、`ruff==0.17.1`；
  `--extra-index-url` 指向 PyTorch CPU 索引。
- [x] 数据生成器不跨章 import；`seed=1010`、切分 `1011`；三领域模板在 `data.py` 内。
- [x] `main.py` 子命令：`inspect`/`train`/`scaling`/`mixture`/`moe`/`contaminate`/`smoke`；
  `contaminate` 标 L3 选做；`run_scaling` 行含 `elapsed_s`，params/loss 与 CSV/README/表 10.4 对齐，ppl/耗时待回填。
- [x] mixture 同一数据 seed/词表/初始化 seed，只改权重；contamination clean/leak 同一初始化 seed，只改注入。
- [x] `tests/` 覆盖数据切分、loss/perplexity、causal mask、拟合、路由、smoke；
  `test_practice.py` 默认 skip。
- [ ] `python main.py inspect`/`train`/`smoke` 实跑：未验证，待本机复跑。
- [ ] `python main.py scaling`/`mixture`/`moe`/`contaminate` 实跑：未验证，待本机复跑。
- [ ] `pytest`/`ruff check`/`ruff format --check`/`python -m compileall -q .`：未验证。
- [x] `make_figures.py` 用标准库生成 4 组 light/dark SVG；不依赖 matplotlib。
- [ ] `make_figures.py` 实跑：未验证；提交的 SVG 为人工校准版，脚本生成同结构底稿。

## G3 事实

- [x] 下一 token 目标、交叉熵/困惑度定义、`C ≈ 6ND` 的“粗略估计”口径已写明。
- [x] Kaplan 2020/Chinchilla 2022 只讲结论与差别，不写具体指数；20 tokens/参数标“经验法则”。
- [x] MoE 参数账按 `d_model=32`、`d_ff=64`、4 专家、top-1 计算：总 16900、激活 4324。
- [x] 论文入口给标题/作者/年份/arXiv 链接；正文不复制原文、不写当前榜单/价格/公司名单。
- [ ] arXiv ID/标题/年份联网二次核对：未验证；起草时按常见入口人工核对。
- [x] 不写死 `torch`/`nanoGPT`/DeepSpeed 版本；工具层只给官方链接与“写作时主流做法”。
- [x] 已填 params/loss/斜率标来源；未知的 ppl/耗时标“按本机复跑回填”，没有编造数字。

## G4 教学

- [x] 核心概念簇 3 个：C10-1 语言模型目标与困惑度（§1–§2）、C10-2 Scaling Law 与计算最优（§3–§4）、C10-3 预训练配方与可信度（§5–§7）。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过，不影响第 47 章。
- [x] 三遍法：直觉（图/类比）→代码（tiny 实验）→原理/边界（公式、失败案例、何时不适用）。
- [x] 必做 1–9、选做 1–7、挑战 1–5；必做与挑战不重复；`contaminate` 只在选做 L3。
- [x] L2 读表 10.7 的注入清单（clean 0 条、leak 80 条），不依赖未回填 loss；L3 才跑 `contaminate`。
- [x] 禁用词“显然/易得/众所周知”静态检查为空。
- [x] 章末有 L1/L2/L3 验收、自检问题与用时；🟡 选读附加验收写明。
- [x] 默认 scaling 4 尺寸按反馈读数（未验证）写为 `slope=+0.0827`、`R²≈0.805`（负结果）；params 按当前 config 填；默认 mixture 按反馈读数写为“无交叉”，不硬画。

## G5 一致

- [x] 术语口径：预训练/语言模型/下一 token/幂律/计算最优/数据配比/MoE/路由/激活参数/去污染等已登记；困惑度（语言模型）与 t-SNE 的 perplexity 消歧；数据污染与“污染率”消歧；规模定律（Scaling Law）不用“缩放定律”；外推（规模定律）与树模型外推分列。
- [x] 案例边界：三领域合成语料，不新增 `case-shiguang.md` 条目；不声称平台真实数据。
- [x] 代码命名：`TinyLM`/`TinyLMConfig`/`lm_loss`/`perplexity`/`train_lm`/
  `evaluate_lm`/`TopKMoE`/`run_scaling`/`run_mixture`/`run_contamination` 前后一致。
- [x] 图号/表号：图 10.1–10.5、表 10.1–10.7；图片路径 `../assets/images/ch46/`。
- [x] 跨章：“第 47 章 P2 不设硬前置、P2 自包含、不 import ch10”“C 第 8 章数据工程/污染 + C 第 9 章配比/CPT”已同步。

## G6 工程

- [x] 类型注解/docstring；无硬编码密钥；无网络/API key；无真实个人信息。
- [x] `README.md` 写安装、命令、预期输出、L1/L2/L3、与 P2 关系。
- [x] `DATA_NOTES.md` 记录生成器、seed、切分、leak 模式，标“教学构造，不是正式数据卡”。
- [x] `CHECKLIST.md`/`review-record.md` 记录已验证/未验证。
- [ ] `pytest`/`ruff`/`compileall`/CI：未验证；`.github/workflows/ch46.yml` 已新增，待跑。

## G7 时效/算力

- [x] 原理层/工具层分开；工具层只给官方链接，不写死版本。
- [x] CPU-only；L1 2–3 小时、L2 4–6 小时、L3 2–4 小时；无 GPU/API key。
- [x] 训练读数标“机器相关”；图 10.2 是趋势示意，图 10.3 按反馈读数（未验证）画；mixture/contamination CSV 同源，scaling CSV 标不完整模板；示意图由 `make_figures.py` 重生成。
- [x] 明确“本章 tiny LM 不是 P2 小 GPT”“不把示意当论文复现”。

## G8 AI 审查

- [x] 本章代码由 AI 起草，`review-record.md` 记录意图、改动、已跑命令、未验证项与残余风险。
- [x] 不把“AI 生成”当验证；未跑测试标“未验证”。
- [x] 不编造 API/数据/实验结果；`torch`/论文入口待联网二次核对。
- [x] 主编/读者试读：通过，内容冻结。
