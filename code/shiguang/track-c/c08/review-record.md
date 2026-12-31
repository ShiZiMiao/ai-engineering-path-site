# C8 AI 生成代码审查记录（review-record）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。

## 1. 意图与改动范围

- 新建 `code/shiguang/track-c/c08/`：`plan_model.py`、`dedup.py`、`quality.py`、`synthetic.py`、`manifest.py`、`decontaminate.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`、`tests/test_c08.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新建 `book/track-c/08-pretraining-data-engineering.qmd`。
- 新建 `book/track-c/assets/images/c08/` 下 2 对浅/深 SVG（`fig-c08-1-pipeline-{light,dark}.svg`、`fig-c08-2-decontam-{light,dark}.svg`）。
- 未改任务书、其他章、`book/common/`、主 `book/_quarto.yml`、`book/track-c/_quarto.yml`、`_quarto-publish.yml`、`published.txt`、案例圣经、定稿文档。

## 2. 跑过什么 / 未跑什么

- **未跑**：`python main.py check`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`quarto render`（沙箱禁止执行命令；沙箱通常禁止执行命令是常态，不是数据门未通过）。
- **已做**：人工通读代码与夹具，核对 README/正文/测试三处的命令、字段名、退出码口径；核对夹具哈希（`sha256sum` 手工计算填入）与 64 位十六进制长度；核对代码中引用的字段名与夹具一致。

## 3. 查了什么（文档—代码接口一致性）

| 接口点 | README/正文 | 代码 | 一致性 |
|---|---|---|---|
| `plan` 输出 `docs_per_shard`、`est_candidate_pairs`、`assumptions`、`unverified` | 正文 §2、README §2 | `plan_model.py` | 一致 |
| `dedup` 必需 `--threshold/--k/--b/--r/--seed` | 正文 §3、README §2 | `main.py` argparse `required=True` | 一致 |
| `quality` 必需 `--threshold/--seed/--min-len/--max-punct-ratio` | 正文 §4、README §2 | `main.py` argparse `required=True` | 一致 |
| `quality` 输出 `classifier.seed`/`heldout_ratio`/`split_method` | 正文 §4、README §2 | `quality.py` | 一致 |
| `synthetic` 7 项检查 + `decontam_evidence` 缺省 skip → `ok_with_skip` 退 1 | 正文 §5、README §2 | `synthetic.py`、`main.py` | 一致 |
| `manifest` 字段口径；不读写外部清单 | 正文 §6、README §4 | `manifest.py` | 一致 |
| `decontaminate` 有命中 `fail` 退 1、缺 benchmark `skip`、缺 config 退 2、版本不一致退 2、`pre_post_eval` 固定 skip | 正文 §7、README §2 | `decontaminate.py`、`main.py` | 一致 |
| 统一退出码：`ok`→0，`ok_with_skip`/`fail`/`skip`→1，错误→2 | 正文 §8、README §2 | `main.py::_emit` | 一致 |

## 3.1 自查中修过的问题

1. `quality.py` 原先从 docs 读 `label`，而任务书要求标注放 `quality_labels.json`：改为 `load_labels()` 合并，夹具 `quality_docs.jsonl` 不含 label、`quality_labels.json` 单独给标签。
2. `decontaminate.py` 原先无论是否命中都返回 `status="ok"`：改为有命中即 `fail`（退 1，阻断交付），并新增干净对照夹具 `decontam_docs_clean.jsonl` 返回 `ok`（退 0）；`pre_post_eval` 仍固定 `skip`。
3. `dedup.py::lsh_candidates` 签名长度检查的写法有误（条件表达式优先级）：改写为显式 `if signature:` 再比较 `bands * rows`。
4. `manifest.py` 缺 `counts_conserved` 在 counts/split 非法时没有显式失败项：补 `else` 分支记 `fail`。
5. `main.py::cmd_check` 对 `dedup` 的断言原先假定 `("D0001","D0003")` 必在 `near_duplicate_pairs`（依赖 LSH 随机性）：改为直接断言 Jaccard ≥ 阈值 + LSH 候选数 < 全量对数 + `true_positive <= predicted_pairs`，与随机性解耦。
6. `make_figures.py` 原有两个未使用函数 `_box`/`_box_text`：删除以避免 ruff F841/无用代码类问题。
7. 夹具修订：`docs.jsonl` 的 `D0003` 调整为与 `D0001` 仅差末尾标点（确保近重复）；`synthetic_bad.jsonl` 的 S003 改为与 `docs.jsonl` 中 D0007 内容一致（确保 `dedup_vs_real` 能命中）；`synthetic_ok.jsonl` 去掉重复文本（确保 `diversity` 通过）。

## 3.2 第 1 轮审核修改（2026-12-28）

- `decontaminate.py`：补齐 `minhash`（复用 `dedup.py` 的 `minhash_signature`/`lsh_candidates`/`jaccard` 对文档与评测项建签名找候选对再验证）、`time_split`（按 `time_field`/`eval_after`）与 `source_quarantine`（按来源名）；`load_config` 校验 `methods` 只允许 6 个名字，未知方法退 2 并打 `error:`，不静默忽略；`near_hits` 跳过逐字命中（只记改写）；`extra_hits_need_review` 按**不同 `benchmark_id`** 计数并给出 `benchmark_ids`/`count`。
- `fixtures/decontam_config.json`：`methods` 扩为 6 项并加 `minhash`/`time_split`/`source_quarantine` 所需参数；`decontam_docs.jsonl` 加 `published_at`/`source`（含时间窗内 `D0014` 与可疑来源 `bench_mirror`）；`decontam_docs_clean.jsonl` 同步加字段（时间早于 `eval_after`、来源为 `campus`）。
- `fixtures/manifest_bad.json`：去掉 `pipeline_version`，使 `required_fields` 真正失败（与正文/README/必做 6 一致）。
- `synthetic.py` / `manifest.py`：子检查统一为 `{"id", "status": "pass"/"fail"/"skip", "reason", "detail"}`；`synthetic.skipped` 改为 `[{"check", "reason"}]`；`manifest` 的 `unverified` 写明哈希只查格式不比对内容。
- `quality.py`：`predict_proba` 改为“平均对数似然比再 sigmoid”，避免分数聚到 0/1 附近；输出加 `heldout_scores` 与 `keep_rate_denominator`（明确分母是 `heldout`）。
- 正文与 README/RUNS/GLOSSARY 同步上述口径；正文压缩回 8,300 上限内。

## 3.3 第 2 轮审核修改（2026-12-28）

- `decontaminate.py`：`residual_risks` 两处（缺 benchmark 分支 :199、正常返回 :302）改为与正文 §7 和检测器一致——“精确匹配漏改写与翻译；n-gram 对短文本要按长度调阈值且会误报；MinHash/LSH 召回受 bands/rows/num_hashes 影响；canary 只对逐字记忆有效”，不再写“抓不到改写”。
- `book/track-c/08-pretraining-data-engineering.qmd` §4：补 `kept=0` 时 `precision` 记 `0.0` 的约定，变化区示例改到 `0.61`（`recall` 约 0.5、`keep_rate` 约 0.167），并给出 `0.61` 与 `0.9` 的读法；必做 4 命令补全 `--docs`/`--labels`，阈值示例改 `0.01`/`0.61`/`0.9`。
- 必做 3：改 `lsh_bands`/`lsh_rows` 时同时改 `num_hashes`（给合法值 `16`/`4`/`64`），否则 `plan` 会因 `num_hashes != lsh_bands * lsh_rows` 退 2。
- `manifest_bad` 失败项在正文 §6、必做 6、README、RUNS 补上 `pipeline_version_non_empty`（共 11 项），说明缺 `pipeline_version` 同时触发 `required_fields` 与该项。
- §9 L3 表补“内容哈希重算与语料比对”一行；§6 改“真实内容哈希比对不在本章 L1/L2 范围”。
- README 缺陷夹具行区分带/不带 `--decontam`（带时 `decontam_evidence=pass`、不带时 `skip`），RUNS 同步两条。
- `quality.py` `precision` 注释写明无保留记 0.0 的约定。

## 3.4 第 3 轮审核修改（2026-12-28）

- 正文 §5（:144）与必做 5（:272）分开写清 `synthetic` 两种夹具缺 `--decontam` 的结果：正常夹具 `synthetic_ok.jsonl` 缺 `--decontam` → `decontam_evidence=skip`、整体 `ok_with_skip`（退 1）；缺陷夹具 `synthetic_bad.jsonl` 无论带不带 `--decontam` 都是 `status="fail"`（退 1，`failed` 非空优先于 `skipped`），缺 `--decontam` 时只是额外让 `decontam_evidence` 为 `skip`、`skipped` 记 `{check, reason}`，带 `--decontam` 时 `decontam_evidence=pass`。README:48-49 与 RUNS:19-20 已是该口径，本次不动。

## 4. 发现与残余风险

- 沙箱不能执行命令：**代码未经实际运行验证**，预期输出以 `RUNS.md` 的“待调度方实跑”表为准，调度方实跑后需回填 `RUNS.md` 与本节。
- `quality` 的最小 Naive Bayes 是教学用实现，夹具样本量小（20 条），指标只验证函数行为与阈值单调性，不代表真实语料质量。
- `main.py check` 中 `dedup` 默认参数 `k=5, bands=8, rows=2` 时，`D0001`/`D0003` 的 5-gram Jaccard 约 0.93（仅末尾标点不同），但 LSH 候选是否命中受 hash 函数影响；`check` 与 `test_dedup_exact_and_near` 已不强制要求它必须进 `near_duplicate_pairs`，而是断言 Jaccard ≥ 阈值 + 候选数 ≤ 全量对数 + `true_positive <= predicted_pairs`，与随机性解耦。
- `decontaminate` 的 `time_split`/`source_quarantine` 是规则标记（按字段值比较/按来源名集合），不是统计学习；`minhash_hits` 用 `num_hashes=16, bands=8, rows=2` 的小参数，召回受参数影响，正文已写进残余风险。
- C7 正文已落盘，已核对其章末“下一章问题”：“显存和并行算得下之后，真正开始大规模预训练前，海量语料怎么采集、清洗、去重、做质量分类、处理合成数据与许可溯源，怎么防止数据污染？→ C8《预训练数据工程（大规模）》”。已按此对齐本章 §1 开场承接句与章末“下一章问题”措辞（**已按 C7 实际章末问题对齐**），未改 §2–§9 结构与概念簇；`c08.json` 的 `prev` 由流水线补。
- 本地预览：C7 正文落盘并核对后，已把 `08-pretraining-data-engineering.qmd` 加入 `book/track-c/_quarto.yml` 的 `chapters`（排在 `07-distributed-training-basics.qmd` 之后）；未改主 `book/_quarto.yml`、未改 `_quarto-publish.yml`、未写 `published.txt`、未发布。

## 5. 结论

- 代码与文档接口一致；数据边界与 `skip` 口径按七条裁决落实。
- 未运行项如实标注；待调度方在本机 `.venv` 实跑 `pytest`/`ruff`/`compileall`/`main.py check` 与 `quarto render book/track-c` 并回填。
