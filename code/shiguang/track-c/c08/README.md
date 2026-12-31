# C8 预训练数据工程（大规模）：分片、去重、质量、合成、溯源与去污染

> **数据声明**：本目录 `fixtures/` 中的文档、标注配对、质量标注、合成记录、清单与评测集登记夹具全部是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。阈值、`k`/`b`/`r`/`seed`、去污染配置均为**显式传入的示例参数**，不是真实语料统计、不是真实集群读数；`plan` 的候选对/内存是**估算非实测**。本目录不联网、不调用 GPU、不调用外部模型、不需要 API key；不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单。

本目录是方向 C 第 8 章（C8）《预训练数据工程（大规模）》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c08
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。首次装 `pytest`/`ruff` 需要联网一次，之后运行时离线。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c08`）执行。**所有阈值、`k`/`b`/`r`、`--seed`、`--min-len`/`--max-punct-ratio`、去污染 `--config` 必须显式传入，没有默认值**：缺参退 2 并在 stderr 打印 `error:`。

```powershell
python main.py plan --fixture fixtures/plan_small.json
python main.py dedup --docs fixtures/docs.jsonl --pairs fixtures/pairs_labels.json --threshold 0.5 --k 5 --b 8 --r 2 --seed 7
python main.py quality --docs fixtures/quality_docs.jsonl --labels fixtures/quality_labels.json --threshold 0.5 --seed 7 --min-len 8 --max-punct-ratio 0.3
python main.py synthetic --records fixtures/synthetic_ok.jsonl --real fixtures/docs.jsonl --decontam fixtures/decontam_config.json
python main.py manifest --fixture fixtures/manifest_ok.json
python main.py decontaminate --docs fixtures/decontam_docs.jsonl --benchmark fixtures/benchmark_items.json --config fixtures/decontam_config.json
python main.py decontaminate --docs fixtures/decontam_docs_clean.jsonl --benchmark fixtures/benchmark_items.json --config fixtures/decontam_config.json
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `plan --fixture fixtures/plan_small.json` | `plan_small.json` | `ok` | 0 | `docs_per_shard`、`est_candidate_pairs` 远小于 `total_pairs`、`assumptions`、`unverified` |
| `plan --fixture fixtures/plan_bad.json` | `plan_bad.json`（`shards=0`） | — | 2 | stderr `error:` |
| `dedup ...` | `docs.jsonl` + `pairs_labels.json` | `ok` | 0 | `exact_dropped=1`、`kept_after_exact=6`、`candidate_pairs <= total_pairs`、`near_duplicate_pairs` 中 D0001/D0003 的 5-gram Jaccard 很高、`labeled_metrics` |
| `dedup` 缺 `--threshold` 或 `--k/--b/--r/--seed` | — | — | 2 | stderr `error:` |
| `quality ...` | `quality_docs.jsonl` + `quality_labels.json` | `ok` | 0 | `classifier`（含 `seed`、`heldout_ratio`、划分方式）、`confusion`、`precision`/`recall`/`keep_rate`、`keep_rate_denominator`、`heldout_scores` |
| `quality` 缺 `--threshold`、`--seed`、`--min-len` 或 `--max-punct-ratio` | — | — | 2 | stderr `error:` |
| `synthetic` + `--decontam` | `synthetic_ok.jsonl` | `ok` | 0 | 7 项检查 `status` 全 `pass` |
| `synthetic` 缺 `--decontam` | `synthetic_ok.jsonl` | `ok_with_skip` | 1 | `checks.decontam_evidence.status="skip"`、`skipped` 里有 `{check, reason}`，`skip` ≠ 通过 |
| `synthetic` 缺陷夹具（不带 `--decontam`） | `synthetic_bad.jsonl` | `fail` | 1 | `failed` 含 `provenance_fields`、`license_recorded`、`dedup_vs_real`；`decontam_evidence` 的 `status="skip"`、`skipped` 记 `{check, reason}` |
| `synthetic` 缺陷夹具（带 `--decontam fixtures/decontam_config.json`） | `synthetic_bad.jsonl` | `fail` | 1 | `failed` 仍含 `provenance_fields`、`license_recorded`、`dedup_vs_real`；`decontam_evidence` 为 `pass`（配置有 benchmark 与 methods） |
| `manifest --fixture fixtures/manifest_ok.json` | `manifest_ok.json` | `ok` | 0 | `checks` 全 `status="pass"` |
| `manifest --fixture fixtures/manifest_bad.json` | `manifest_bad.json` | `fail` | 1 | `failed`（11 项）：`required_fields`、`pipeline_version_non_empty`、`source_id_non_empty`、`license_not_unknown`、`content_hash_sha256`、`shards_present`、`split_valid`、`counts_conserved`、`lineage_present`、`seed_int`、`synthetic_flag` |
| `decontaminate ... decontam_docs.jsonl ...` | 带泄漏夹具 | `fail` | 1 | `exact_hits`/`near_hits`/`minhash_hits`/`canary_hits`/`time_split_hits`/`source_quarantine_hits` 有命中；`pre_post_eval` 为 `skip`；`extra_hits_need_review` 按不同 `benchmark_id` 计数（夹具里 D0010 同时含 B002 与 B004，`count=2`、`benchmark_ids=["B002","B004"]`） |
| `decontaminate ... decontam_docs_clean.jsonl ...` | 干净夹具 | `ok` | 0 | 无命中；`pre_post_eval` 仍为 `skip`（`ok` 只表示检测无命中） |
| `decontaminate --docs ...`（缺 `--benchmark`） | — | `skip` | 1 | `skipped` 写明原因；`pre_post_eval` 为 `skip` |
| `decontaminate --docs ... --benchmark ...`（缺 `--config`） | — | — | 2 | stderr `error:` |
| `decontaminate` 版本不一致 | 改 `benchmark_version` 的副本 | — | 2 | stderr `error:`（评测集版本漂移） |
| `decontaminate` 配置含未知方法名 | 改 `methods` 加 `minhashx` 的副本 | — | 2 | stderr `error:`，不静默忽略 |
| `check` | 内置断言 | — | 0 | `check: ok（7 组断言通过）` |

**统一状态与退出码**：JSON 到 stdout；子命令 `status` 取 `ok` / `ok_with_skip` / `fail` / `skip`。子检查：`synthetic` 的 `checks` 是字典、`manifest` 的 `checks` 是列表，每项 `{"id", "status", "reason", "detail"}`，`status` 取 `pass` / `fail` / `skip`（`skip` 必有非空 `reason`）；`synthetic` 的 `skipped` 是 `[{"check", "reason"}]`，`failed` 是检查名列表。退出码：`ok` → 0；`ok_with_skip` 或 `fail` 或 `skip` → 1；参数/输入/夹具结构错误 → 2（stderr 打印 `error:`）。**`ok_with_skip` 与 `skip` 都不是通过**。

**`pre_post_eval` 口径**：本章不训练模型，`decontaminate` 输出 `pre_post_eval: {"status": "skip", "reason": "..."}`，`reason` 必填；这个 `skip` 不等于通过，报告里不得写成 `pass`。

## 3. 夹具声明

`fixtures/` 是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**：

- `plan_small.json` / `plan_bad.json`：分片与成本估算的构造参数（100 万条、16 分片、近重复率 12%；坏夹具 `shards=0`）；
- `docs.jsonl`：7 条构造商品文本，含 1 条精确重复（`D0002`）与 1 条近重复（`D0003`）；
- `pairs_labels.json`：人工标注配对，`label=1` 为近重复对，`label=0` 为非近重复对；
- `quality_docs.jsonl` / `quality_labels.json`：10 条合格 + 10 条低质构造文本及标注；
- `synthetic_ok.jsonl` / `synthetic_bad.jsonl`：合成记录，缺陷夹具含缺生成器、`license=unknown`、与真实语料重复；
- `manifest_ok.json` / `manifest_bad.json`：清单字段夹具，坏夹具缺 `pipeline_version`、`source_id` 为空、`license=unknown`、`content_hash` 非法、`shards` 空、`split` 用 `dev` 非法键、`counts` 与 split 不守恒、`lineage` 空、`seed`/`synthetic` 类型错；
- `benchmark_items.json` / `decontam_config.json` / `decontam_docs.jsonl` / `decontam_docs_clean.jsonl`：评测集登记表、阈值配置（`methods` 含 `exact`/`ngram`/`minhash`/`canary`/`time_split`/`source_quarantine` 及各所需参数）、带精确/n-gram/canary/时间/来源泄漏的文档与干净对照。

ID 用泛化前缀（`D`/`Q`/`S`/`B`），无真实个人信息、无真实许可证文本。改夹具做演练请先复制到 `out/` 副本（`out/` 已在 `.gitignore` 忽略），不要改 `fixtures/` 源。

## 4. 模块分工

| 文件 | 作用 |
|---|---|
| `plan_model.py` | 分片与成本估算（候选对、内存量级、假设与未验证清单） |
| `dedup.py` | 规范化 + SHA-256 精确去重；MinHash 签名 + LSH 分桶 + Jaccard 验证；标注配对上的 `recall`/`precision` |
| `quality.py` | 规则过滤 + 纯标准库 Naive Bayes 质量分类器；固定 seed 切 held-out；`precision`/`recall`/`keep_rate` |
| `synthetic.py` | 合成数据验证清单（标记、溯源、许可、与真实/彼此去重、多样性、去污染证据） |
| `decontaminate.py` | 评测集登记核对 + 级联去污染（`exact`/`ngram`/`minhash`（复用 `dedup.py` 的 MinHash/LSH）/`canary`/`time_split`/`source_quarantine`）+ 额外命中（按不同 `benchmark_id` 计数）与残余风险；`pre_post_eval` 固定 `skip` |
| `manifest.py` | 清单字段口径与校验（在已登记的四类核心字段上扩展）；只定义与校验，不读写外部清单 |
| `main.py` | CLI 与统一退出码 |
| `make_figures.py` | 生成 `book/track-c/assets/images/c08/` 下 2 对浅/深 SVG（纯字符串模板，不依赖 matplotlib） |
| `practice.py` | 4 个 TODO 练习，未实现时 pytest 自动 skip（不是环境问题） |
| `tests/test_c08.py` | 软件测试（不是模型评测） |

## 5. 未验证项

- 本机写作环境沙箱禁止执行 Python 命令：`main.py` 各子命令、`pytest`、`ruff`、`compileall` 的实际输出**未运行**，见 `RUNS.md`；预期输出以 `RUNS.md` 的“待调度方实跑”表为准。
- 真实分布式平台（Spark/Ray/Beam/Dask）、对象存储、大规模去重库与真实抓取：L3 地图，未验证。
- `decontaminate` 的去污染前后模型分数：本章不训练模型，`pre_post_eval` 固定 `skip`。
- macOS/Linux、CI、浏览器深浅图目检。
