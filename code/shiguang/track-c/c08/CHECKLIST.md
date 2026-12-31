# C8 自查清单（CHECKLIST）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。

## 范围与概念

- [x] 方向 C 第 8 章 C8；独立章，不走公共源；H1 `# 预训练数据工程（大规模）`，不写章号。
- [x] 3 个概念簇：C-C8-1 流水线与分布式去重（§2–§3）；C-C8-2 质量分类器与合成数据（§4–§5）；C-C8-3 许可溯源与大规模去污染（§6–§7）；§1 与 §9 L3 不计簇。
- [x] 不重讲 C1、基础册第 46/47/50 章、C2、C6、C7 同层；不展开 C9–C12、E2、E5 题单。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号。

## 数据与边界

- [x] 不新增案例事实、ID、字段、seed、切分、读数；不改基础册已登记读数。
- [x] 未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单（`manifest.json`）；§6 只定义字段口径与校验器。
- [x] 阈值、`k`/`b`/`r`/`seed`、`--min-len`/`--max-punct-ratio`、去污染 `--config` 全部显式传入、无默认；缺参退 2 并在 stderr 打 `error:`。
- [x] `pre_post_eval` 固定 `{"status": "skip", "reason": "..."}`，`reason` 必填；`skip` ≠ 通过、`ok_with_skip` ≠ 通过且退 1；干净夹具 `status="ok"` 只表示检测无命中，不表示 `pre_post_eval` 通过；JSON、README、正文、章末验收、自检题口径一致。
- [x] `synthetic`/`manifest` 的 `checks` 每项 `{"id", "status", "reason", "detail"}`（`status` 取 `pass`/`fail`/`skip`，`skip` 必有 `reason`）；`synthetic.skipped` 为 `[{"check", "reason"}]`。
- [x] `decontaminate` 的 `methods` 支持 `exact`/`ngram`/`minhash`/`canary`/`time_split`/`source_quarantine`；未知方法退 2 不静默忽略；`near_hits` 只记非逐字改写；`extra_hits_need_review` 按不同 `benchmark_id` 计数；`minhash` 复用 `dedup.py` 的 MinHash/LSH。
- [x] `dedup` 的 `--k` 是字符 shingle 长度，MinHash 签名长度是 `b × r`；`dedup` 用单机字典模拟全局去重、未实现真正分片与归约端（正文与代码注释写明）。
- [x] `quality` 的 `keep_rate` 是 held-out 保留率（`kept / heldout`，`keep_rate_denominator` 写明分母）；输出含 `heldout_scores`；`predict_proba` 为平均对数似然比再 sigmoid。
- [x] `manifest_bad.json` 缺 `pipeline_version`（`required_fields` 失败），并覆盖 `source_id` 空、`license=unknown`、哈希非法、`shards` 空、`split` 用 `dev`、`counts` 不守恒、`lineage` 空、`seed`/`synthetic` 类型错；哈希只校验格式不比对内容。
- [x] 术语 `SimHash`/`Hamming 距离`/`朴素贝叶斯`/`SimHash` 在正文首次出现给中文名 + 定义 + 类比并登记 `GLOSSARY.md`。
- [x] 合成数据只限预训练语料验证，不构造 SFT/偏好数据；不调用外部模型。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云。
- [x] 子命令：`plan`/`dedup`/`quality`/`synthetic`/`manifest`/`decontaminate`/`check`/`figures`；退出码 `ok`→0，`ok_with_skip`/`fail`/`skip`→1，错误→2（stderr `error:`）。
- [x] 夹具声明与 `RUNS.md`/`CHECKLIST.md` 开头一致。
- [ ] 本机实跑 `pytest`/`ruff`/`compileall`/`check`：未运行（沙箱禁止执行命令），见 `RUNS.md`。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c08/fig-c08-1-pipeline-{light,dark}.svg`、`fig-c08-2-decontam-{light,dark}.svg`；正文写 `assets/images/c08/...`，`{.only-light}`/`{.only-dark}` 各引一次。
- [x] Mermaid 1 张（§3 LSH 候选生成，`flowchart LR`）；`make_figures.py` 可重生成 2 对 SVG；不做动画。
- [x] 不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。

## 结构门与文件

- [x] 正文 `book/track-c/08-pretraining-data-engineering.qmd`；代码 `code/shiguang/track-c/c08/`；图片 `book/track-c/assets/images/c08/`。
- [x] 章首轻量（一行摘要 + 折叠“本章怎么读”）；章末合并为 1 个 unnumbered H2 + H3（必做/选做/挑战/验收/自检/用时）。
- [x] 自检先问后答；L3 标 🔴 可跳过、不影响 C9 及后续；统一验收只看 L1/L2。
- [x] 未改主 `book/_quarto.yml`、`book/track-c/_quarto-publish.yml`、`published.txt`；未发布；按裁决 #7 仅在 C7 正文落盘并核对后把本章加入 `book/track-c/_quarto.yml` 的 `chapters`（排在 `07-distributed-training-basics.qmd` 之后）供本地 render 预览。
- [x] 未改其他章、未改 `docs/case-shiguang.md`、`docs/*-定稿.md`、`pipeline/state/c08-task-book.md`；按先例在 `GLOSSARY.md` 追加本章术语行与离线教学说明。
- [x] C7 正文落盘后已核对其章末“下一章问题”，只改 §1 承接句与章末“下一章问题”措辞，不改 §2–§9 结构与概念簇（交付记“已按 C7 实际章末问题对齐”）。
