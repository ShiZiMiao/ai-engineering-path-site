# C1 数据管道与标注参考实现（只读派生基础册第 47 章《P2 小 GPT》的 P2 教学语料）

本目录是方向 C 第 1 章（C1）《数据管道与标注》的 C 册专属示例。通用清洗/去重/切分/三类数据测试/数据卡模板在 `code/shiguang/common/data-pipeline/`（公共包）；本目录只做三件事：

1. **只读获取基础册第 47 章《P2 小 GPT》的 P2 教学语料**（`p2_readonly.py`）；
2. **生成只读派生切片清单** `out/manifest.json`、`out/stats.json`、`out/checks.json`、`out/DATA_CARD.md`（`slice_manifest.py`）；
3. **C1 数据测试与练习**（`c1_checks.py`、`practice.py`、`tests/test_c1.py`）。

不生成后续继续预训练与对齐实验包，不修改 P2 语料源数据与源读数，不改 `code/shiguang/foundation/ch47/`；临时语料只写系统临时目录并在退出时清理，不提交仓库、不发布。

## 0. 数据来源与只读边界

- 数据口径：基础册第 47 章《P2 小 GPT》的 P2 教学语料（合成商品标题/描述文本，`seed=2041`，原始 12,000 条，80/10/10 切分，train 6,720 / val 840 / test 840，设计值）。
- 行字段许可：`license` 取值为 `synthetic-a`、`synthetic-b`（`unknown` 来源已整源排除）；这行字段只是来源标签。
- 数据卡许可栏：统一写“数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名”（`slice_manifest.py` 生成时写入，`tests/test_c1.py` 断言卡片包含该口径与行字段两种值）。
- 只读来源：基础册第 47 章《P2 小 GPT》的 `code/shiguang/foundation/ch47/corpus.py`。`p2_readonly.py` 只按文件路径导入它并在内存中生成语料，不复制生成器、不改 seed/字段/ID/切分。
- 本目录不出现平台真实商品文本、真实用户信息；合成语料不代表平台分布，不用于平台结论。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c01
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；`p2_readonly.py`、`slice_manifest.py` 只用标准库。

## 2. 语料入口：A 主路径与 B 降级路径

- **主路径 A（优先）**：公共包 `code/shiguang/common/data-pipeline/` 提供 `--corpus p2` 只读适配后，由本目录的清单脚本改为调用公共包适配器；公共包尚未提供该开关时，本机目前走降级路径 B。
- **降级路径 B（当前默认）**：`p2_readonly.py` 只读调用基础册 `code/shiguang/foundation/ch47/corpus.py` 的 `build_corpus`，在内存中生成 P2 语料；若基础册代码不存在，`python p2_readonly.py` 与 `python slice_manifest.py --out-dir out` 都会给出明确错误并映射为退出码 2：

  ```text
  input_error: 未找到基础册 ch47/corpus.py：<path>；请确认在仓库内运行，或设置 SHIGUANG_CH47_DIR
  ```

  基础册代码不在默认位置时，可用环境变量 `SHIGUANG_CH47_DIR` 指向 `ch47` 目录。
- 两条路径都只读 P2 语料口径，不修改源文件、不改行/读数；临时快照写入系统临时目录并在退出前清理。

## 3. 命令链与预期输出

在本目录（`code/shiguang/track-c/c01`）执行：

```powershell
python p2_readonly.py
python slice_manifest.py --out-dir out
python -m pytest -q
```

公共包（另一目录）的命令链见 `code/shiguang/common/data-pipeline/README.md`：

```powershell
cd ../common/data-pipeline
python main.py clean-dedup-split
python main.py check
python main.py tests
python -m pytest -q
```

**两套链不是同一组数字**：公共包默认跑 `fixtures/` 里的 12 行测试小样例，写出 `runs/fixture-output/ledger.json`；本目录跑基础册第 47 章 P2 语料 12,000 条，写出 `out/stats.json`（字段名 `*_dropped` 表示掉量）。正文与练习里的 `stats` 指 `out/stats.json`，`ledger` 指公共包的 `ledger.json`。

### 3.1 `python p2_readonly.py`

预期输出格式（计数以本机复跑为准，不预填读数）：

```text
raw=<int> license_dropped=<int> clean_dropped=<int> exact_dropped=<int> near_dropped=<int> final=<int> train/val/test=<int>/<int>/<int> seed=2041
```

按基础册第 47 章 P2 语料的设计值，raw 12,000、许可掉量 1,200、清洗掉量 600、精确掉量 600、近重复掉量 1,200、final 8,400、train/val/test 6,720/840/840；复跑若与设计值不同，以本机输出为准并在数据卡里解释差值。

### 3.2 `python slice_manifest.py --out-dir out`

运行后写出并打印：

```text
raw=<int> ... final=<int> train/val/test=<int>/<int>/<int>
checks: schema=pass, license=pass, pii=pass, split_disjoint=pass, exact_split_overlap=pass, near_split_overlap=pass, contamination=skip, counts=pass, ngram_overlap=pass
skipped: contamination: 无外部评测集（未提供 eval_texts），跳过污染检查
out_dir: out
```

退出码：`0` 无 `fail`（可含 `skip`）；`1` 有数据测试 `fail`；`2` 参数或输入错误（找不到基础册 `ch47/corpus.py`、`--raw-docs` 小于 100、`--near-threshold` 不在 `(0, 1]` 等），错误打印到 stderr，前缀 `input_error:`。`skip` 不算失败，但会列在 `skipped` 里。`out/` 是运行产物，已在 `.gitignore` 中忽略，不提交仓库、不发布。

输出文件：

| 文件 | 内容 |
|---|---|
| `out/manifest.json` | 只读派生切片清单：来源基础册第 47 章《P2 小 GPT》的 P2 教学语料、seed=2041、近重复阈值、计数、split 计数与各 split JSONL 快照 SHA-256、生成命令、`temp_cleaned`、`note`（写明不是后续继续预训练与对齐实验包、不改源语料） |
| `out/stats.json` | 本机复跑的语料统计（raw/各掉量/final/train/val/test、seed、阈值、overlap 读数） |
| `out/checks.json` | C1 数据测试结果：`schema`、`license`、`pii`、`split_disjoint`、`exact_split_overlap`、`near_split_overlap`、`contamination`、`counts`、`ngram_overlap` 各自 `status`（`pass`/`fail`/`skip`）、`reasons`，顶层 `skipped` 列出所有跳过项与原因 |
| `out/DATA_CARD.md` | C1 数据卡：名称/用途、来源基础册第 47 章《P2 小 GPT》的 P2 教学语料、字段、行字段许可、卡片许可标签（待确认 / 教学示例）、规模、切分、去重口径、许可/隐私、已知偏差、数据测试、显式跳过、不适用、维护 |

### 3.3 数据测试说明

- `schema`：必填字段 `doc_id, source, license, category, condition, selling_points, title, description, raw_text` 齐全，`doc_id` 非空；
- `license`：白名单 `synthetic-a`、`synthetic-b`（`unknown` 来源应已在许可过滤整源排除）；
- `pii`：`raw_text`、`selling_points`、`title`、`description` 不含 PII 占位符；
- `split_disjoint`：`doc_id` 不跨 split；
- `exact_split_overlap`：跨 split 精确重复哈希交集为 0；
- `near_split_overlap`：跨 split 近重复（字符 5-gram Jaccard ≥0.9）命中即 `fail`；
- `contamination`：评测污染检查——没有外部评测集（未提供 `eval_texts`）时返回 `skip` 并写明“无外部评测集”，**不伪装成 pass**；提供评测文本时按精确子串或字符 5-gram 包含率 ≥0.7 判命中，命中即 `fail`；该参数仅 Python 调用 `build(..., eval_texts=[...])` 与测试可触发，CLI 暂不提供；
- `counts`：`raw − license − clean − exact − near == final`，且 `train+val+test == final`；
- `ngram_overlap`：只报告 n-gram 重叠读数，不判 `fail`；模板/常见短语会造成非零重叠，需抽样复核并写入数据卡。

`tests/test_c1.py` 验证小规模链路（`raw_docs=100` 的构造测试）与正反例：跨 split 同 `doc_id`、跨 split 同文本、跨 split 近重复、污染命中、许可不明、PII 占位符（标题字段也要能抓到）、缺字段、计数不守恒、参数校验错误（`--raw-docs`/`--near-threshold`）。

### 3.4 工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

## 4. 练习

`practice.py` 有 3 个 TODO，输入输出约定写在各自 docstring 里：

1. `license_decision(sources)`：输入 `{来源名: (行字段许可标签, 行数)}`，输出含 `keep`、`exclude`、`excluded_rows`、`record` 的字典；空字典有明确返回值；
2. `before_split_leak(splits)`：统计跨 split 精确重复（按 `raw_text`），例：train 与 val 各有一行同文本返回 1；空字典返回 0；
3. `count_conservation(stats)`：校验 `raw − 四项掉量 == final` 且 `train+val+test == final`；空字典或缺失键返回 False。

`tests/test_c1.py` 的 `test_practice_assertions` 在未实现时捕获 `NotImplementedError` 自动 skip，实现后自动执行并用断言校验返回值；不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录的清单是基础册第 47 章 P2 语料的**只读派生视图**，不是新数据集；不新增数据登记，不改基础册第 47 章 P2 语料的源文件与设定。
- 不提前使用后续继续预训练与对齐实验包，不引基础册第 48–50 章（SFT 指令数据、偏好数据、评测集）的数据行；数据卡必须写明不用于 SFT 指令数据（基础册第 48 章）、评测集（基础册第 50 章）、后续继续预训练项目与平台结论。
- 不含真实商品文本、真实用户信息；不调用外部模型，不需要 API key，无 GPU。
- 本机未验证项（以实际为准）：macOS/Linux/CI、真实 `quarto render`；本轮修改后工程门与复跑待调度方实跑，见 `RUNS.md` 和 `review-record.md`。
- 写作时主流做法：小规模准入用 Python 标准库脚本 + 契约文件 + pytest 数据测试 + 数据卡；大规模再上分布式批处理（细节回链 C8）。工具 API 2–3 年一变，请查官方文档：pandas <https://pandas.pydata.org/docs/>；pytest <https://docs.pytest.org/>。
