# 第 9 章审查记录（基础·下：Tokenizer、Embedding 与 HuggingFace）

> 状态：**主编审核与读者试读通过；内容冻结**。工程门（ruff/format/
> compileall/pytest/quarto/CI）与 HF 联网示例待调度方实跑；本章尚未发布。
> BPE/token 读数按本机读数回填；模型参数量、余弦、下载大小与未跑项标
> “待调度方实跑/未验证”。本文不把静态核对写成运行通过。
>
> 本文件是 `review-record/chl09.md` 的代码目录同步副本；两处结论一致。
> `review-record/ch09.md` 属于基础上第 9 章《数据结构进阶》，本文件不覆盖它。

## 1. 意图

在基础·下第五部第 9 章讲清“文本 → token → id → 向量”的链路：字符/词/子词
取舍、手写 BPE、词表与 special tokens、token 计数、`nn.Embedding` 查表、
预训练静态词向量与上下文表示、HuggingFace `AutoTokenizer`/`AutoModel`/
`pipeline`、模型卡/许可证与选型。L1（§1–§4）不下载模型/不访问 Hub（仍需安装
PyTorch 等依赖）；L2（§5–§6）首次联网；
不做句向量、对比学习、训练/微调。

## 2. 改动

- 新增 `book/foundation-lower/09-tokenizer-embedding-huggingface.qmd`。
- 新增 `code/shiguang/foundation/ch45/`（数据、BPE、embedding、HF demo、CLI、
  练习、测试、图脚本、README/DATA_NOTES/CHECKLIST/review-record）。
- 新增 `book/assets/images/chl09/` 的 4 组 light/dark SVG；图 9.5 为正文 Mermaid。
- 新增 `.github/workflows/chl09.yml`（只跑离线测试）。
- `book/_quarto.yml` 在 `08-attention-transformer.qmd` 后加入本章。
- 同步 `GLOSSARY.md`、`DEPENDENCIES.md`、`STYLE.md` 的第 9 章条目。
- `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt` 未加本章。
- 根目录 `requirements.txt` 保持“暂无依赖”不动。

## 3. 已运行命令

- 已执行静态检查：`grep` 统计 CJK 约 8,283（含章首 blockquote）、8 个 H2
  （7 个编号 + 1 个 unnumbered 章末块）、无“显然/易得/众所周知”、无
  `Hugging Face`/`M350`/`SP-01`/`ModelScope`；`ls` 核对代码/测试/8 个 SVG；
  `grep` 核对 `_quarto.yml` 顺序。
- 尝试 `python -m compileall`、`pytest -m "not network"`、`make_figures.py`：
  沙箱权限拦截，未产生结果。
- 收尾阶段尝试 `ruff check .`、`py -3.12 -m compileall -q .`、
  `quarto render book --to html`：均被沙箱权限拦截，未产生结果；不写成通过。
- 待调度方本机执行：`pytest -m "not network"`、`ruff check .`、
  `ruff format --check .`、`python -m compileall -q .`、`python main.py bpe`、
  `encode`、`count`、`embed`、`smoke`；联网执行 `compare`/`hf` 并记录
  model ID、revision、license、文件与大小、命令与输出；渲染 `quarto render book`
  并看浅色/深色图与 Mermaid。

## 4. 已验证（静态）

- 正文 CJK 约 8,283（grep 统计，含章首 blockquote；正文口径以主编复核为准）；
  7 节 + 章末块；单节 CJK 约 641–1,314（人工分段 grep），在 600–1,400 内；
  §6 约 1,314，未超 1,500 例外线。
- 数据：400 条标题 + 240 条工单 = 640；标题键盘 300/耳机 60/不粘锅 40；
  型号池 K87/K104/TWS-1/TWS-2/MECH-87/MECH-104；无 M350/SP-01。
- BPE 手算表：初始 12 token（4 special + 7 字符 + `</w>`），4 轮后 16；
  合并顺序 `盘+</w>` → `键+盘</w>` → `机+械` → `机械+键盘</w>`；正文、表 9.2
  与 `test_first_merges_on_tiny_corpus` 已按代码的 `</w>` 独立符号语义对齐；
  测试实跑待调度方（本轮不写成通过）。
- `nn.Embedding(12, 8)` 参数量 96；`padding_idx=0` 行全 0；代码/测试断言静态
  一致，实跑待调度方。
- 字符数 26/73/27/11；非空格 20/64/21/10（人工计数）；四行 BPE token 数为
  7/74/28/10（按本机读数回填）。
- `embed` 不 import `transformers`；`compare`/`hf` 在函数内 lazy import；
  `static_context_demo` 对 `get_input_embeddings() is None` 有守卫。
- `hf_demo.run()` 返回失败段数；`main.py hf` 在任一段失败时退出码非 0；
  静态核对，实跑待调度方。
- `hf --local-files-only` 时 `license_summary` 跳过 `model_info`，需直接看
  本地 README/LICENSE；静态核对，实跑待调度方。
- `requirements.txt` 锁定直接 import 的 `transformers`、`huggingface_hub`，以及
  影响 token 化/权重加载的 `tokenizers`、`safetensors`；torch 沿用
  `2.15.0+cpu` 与 `--extra-index-url`。
- `pyproject.toml` 注册 `network` marker；CI 跑 `pytest -m "not network"`。
- 图/表/命令/路径人工核对；无第 1–8 章正文改动。

## 5. 待调度方实跑

- 工程门：pytest、ruff check、ruff format --check、compileall、quarto 渲染、CI。
- `main.py bpe`/`encode`/`count`/`embed`/`smoke` 的读数：`chars=141`、
  `vocab=300`、`merges=155`、BPE token 7/74/28/10 已回填；待调度方复跑核对；
  余弦仍按本机读数回填。
- `compare`：Qwen2.5-0.5B tokenizer 与 GPT-2 tokenizer 的 token 数；模型卡/
  许可证/下载大小；`revision` 用 commit hash。
- `hf`：`ckiplab/bert-tiny-chinese` 的 config/参数量/hidden states/静态与
  上下文余弦/pipeline 输出/license；若模型不可用，换同级 tiny 中文 BERT 并记录。
- `make_figures.py` 未运行；提交的 SVG 为手写同布局版本，重跑会覆盖。
- macOS/Linux；`torch==2.15.0+cpu`、`transformers==4.57.1`、
  `huggingface_hub==0.36.0`、`tokenizers==0.22.1`、`safetensors==0.4.5`
  为 requirements 锁定版本，需按本机 pip 可用性复核。

## 6. G1–G8

| 门 | 状态 | 说明 |
|---|---|---|
| G1 结构 | 静态通过 | 7 H2 + 章末块；目录/引用/图表编号已同步 |
| G2 代码 | 待调度方实跑 | 离线命令与 pytest 未执行；HF 未联网 |
| G3 事实 | 部分 | 公式/形状/手算表静态核对；API/模型卡/许可证未联网复核 |
| G4 教学 | 静态通过 | 3 概念簇；L1→L2→L3；无“显然” |
| G5 一致 | 静态通过 | 术语/数据/命令/图表一致；`HuggingFace` 统一 |
| G6 工程 | 待调度方实跑 | CI/README 运行未跑 |
| G7 时效/算力 | 通过（静态） | L1 不下载模型/不访问 Hub（仍需安装 PyTorch）；L2 网络降级路线；工具层/原理层标注 |
| G8 AI 审查 | 部分 | 本记录有；运行时证据待跑 |

## 7. 边界说明

- **§4 只做随机初始化**：`nn.Embedding` 查表/形状/参数量/余弦；预训练静态
  向量与上下文 hidden states 在 §5；L1 因此不访问 Hub/不下载模型（仍需安装 PyTorch）。
- **不做句向量/对比学习**：句向量、pooling 检索、对比学习留第 17 章；
  ANN/向量库/rerank 留第 18 章；本章余弦只演示“能算/不同”。
- **不做训练/微调**：§5 只做 CPU 前向与特征提取；不训练语言模型、不做 SFT。
- **不写 ModelScope/固定镜像**：正文只写官方 Hub、`HF_ENDPOINT` 机制、
  `local_files_only`/本地目录；镜像示例标第三方、不保证可用、不写死域名。
- **不新增 case bible**：不新增 `docs/case-shiguang.md` §6.x；标题/工单是
  教学构造；`DATA_NOTES.md` 不是正式数据卡。
- **不随书分发模型**：Qwen 只取 tokenizer，不下载 0.5B 全量权重；不提交
  模型/tokenizer fixture；GPL/CC BY-NC/custom 权重是否随书分发需单独确认。
- **E5 不改**：手写 BPE 不进 E5 §2.3；本轮不改 E5 定稿。

## 8. 残余风险

- **模型可用性/许可证**：`ckiplab/bert-tiny-chinese`、Qwen2.5-0.5B、GPT-2 的
  model ID/许可证/下载大小未联网复核；写作时需逐条核模型卡。若 tiny 模型
  不可用，换同级 Apache-2.0/MIT 中文 BERT，并同步正文/README/review record。
- **版本兼容**：`transformers==4.57.1`/`huggingface_hub==0.36.0`/
  `tokenizers==0.22.1`/`safetensors==0.4.5` 与 `torch==2.15.0+cpu` 的组合未实测；
  requirements 锁定版本可能需按本机调整。
- **BPE 可逆性**：手写版只保证本章单空格语料可逆；多空格/换行/规范化不保证；
  正文与 README 已写明，测试只覆盖本章语料。
- **合成数据模板痕迹**：640 条短文本句式重复；BPE 合并会记住模板，不能把
  vocab/merge 结果当成真实业务词表。
- **字符数/CJK 计数**：字符数为人工计数，CJK 为 grep 统计；主编复核时可能
  有 ±数十字差异；正文 8,283 在 8,000–8,300 内。
- **ruff format**：代码按 black-ish 风格写，未跑 `ruff format --check`；
  调度方若报格式差异，先跑 `ruff format .` 再复跑测试，不改语义。
- **Mermaid/图**：未渲染；图 9.5 用 `flowchart TB`，需在浅色/深色两版下
  视觉检查；SVG 为手写同布局版本，`make_figures.py` 未运行。

## 9. 发布前缺口（对照 `docs/AI工程之路-发布方案.md`）

1. `book/_quarto-publish.yml`：加入
   `foundation-lower/09-tokenizer-embedding-huggingface.qmd`（`part-5.qmd` 已在）。
2. `code/shiguang/foundation/published.txt`：加入 `ch09`。
3. `scripts/check_site.sh`：硬编码示例代码清单已含 `code/shiguang/foundation/ch44/`，
   需补 `ch09` 入口文件。
4. `docs/ai-engineering-path-site-README.md`：“基础·下（连载中）”已列 1–8 章，
   需补第 9 章。
5. 用发布配置渲染，执行 `scripts/stage_site_code.sh`、复制站点 README、
   `touch book/_book/.nojekyll`、`scripts/check_site.sh`；检查图 9.1–9.5、
   表 9.4 空白练习表、Mermaid、浅色/深色与导航。
6. 调度方实跑 ruff/format/compileall/pytest/quarto/CI；复跑核对已回填的
   `chars=141`、`vocab=300`、`merges=155`、BPE token 7/74/28/10；回填
   Qwen/GPT-2 与 tiny 模型读数。
7. 由主编触发 `Publish Site`，按发布方案验证 GitHub Pages；不自行发布。

## 10. 第 1 轮审核修改（2026-12-14）

- 对齐 `</w>` 独立符号语义：正文/表 9.2/`test_first_merges_on_tiny_corpus` 改为
  `盘+</w>` → `键+盘</w>` → `机+械` → `机械+键盘</w>`；表 9.2 标“手算，5 条文本”。
- 表 9.3 非空格改为 20/64/21/10；BPE token 数按实跑回填 7/74/28/10。
- L1 改为“不下载模型/不访问 Hub，但仍需安装 PyTorch 等依赖”；去掉未实测的
  “20–40MB”与“零下载”。
- README 全量 BPE 首行改为 `新+</w>`，并注明与小语料手算不是同一组数据。
- 记录去掉“测试断言一致”，改为“静态对齐、测试实跑待调度方”。
- `hf_demo.run()` 返回失败段数；`main.py hf` 任一段失败时退出码非 0。
- 选型五问区分“召回 embedding / 精排 cross-encoder”，Mermaid 的 D1/D2 接到 E。
- `test_practice.py` 改用真实 `BPETokenizer` 与张量，不再向 TODO 传 `None`；
  必做 4 改为先跑 `test_practice.py` 再跑 `test_bpe.py`。
- `requirements.txt` 增锁 `tokenizers==0.22.1`、`safetensors==0.4.5`。

## 11. 第 2 轮审核修改（2026-12-14）

- 恢复表 9.4（Qwen/GPT-2 两列，空白待填）；L2 必做 7 的“填表 9.4”重新成立，
  `CHECKLIST.md` 的“表 9.1–9.5”成立。
- 必做 5 从“填表 9.3”改为“用本机复跑核对表 9.3 的 BPE 列（7/74/28/10）”。
- `license_summary` 接受 `local_files_only`，True 时跳过 `model_info`；README 与
  §5 说明模型卡/license 段离线时跳过，需看本地 README/LICENSE。
- README 填入 `chars=141`、`vocab=300`、`merges=155`、`sample chars=26 tokens=7`；
  DATA_NOTES 同步；CHECKLIST/review record 改为“已回填，待调度方复跑”。
- `test_hf_token_count`/`test_model_card_fields` 加 `@pytest.mark.network`。
- README 数据口径改为“标题 seed 909、工单 seed 707、取子集 seed 717”。

## 12. 收尾结论

- 内容：主编审核与读者试读结论均为**通过**；正文/代码/图/文档冻结。
- 结构：7 个编号 H2 + 1 个 unnumbered 章末块；图表编号、跨章引用、
  `_quarto.yml` 已静态核对。
- 字数：CJK 约 8,283（grep 统计，含章首 blockquote；正文口径以主编复核为准）。
- 工程门：待调度方实跑；未写成通过。
