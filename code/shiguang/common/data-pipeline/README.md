# 共享数据管道最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_events_pipeline.csv`、`fixture_timestamp_leak.csv`、`fixture_double_label.csv` 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。文件名以 `fixture_` 开头、文件头注释、正文首次出现处三处都标注；ID 用泛化前缀 `FX`，不使用 `SP`/`U`/`BI`/`LE` 等已登记前缀；不写入任何 `summary.json`，不作为验收 gold。

本目录是方向 B/C 共用公共章《数据管道与标注》的最小共享代码：清洗 → 去重 → 切分、三类数据测试（schema/分布/泄漏）、raw agreement 与 Cohen's kappa。Python 3.12；核心只用标准库，不联网、不用 GPU、不用 Spark；输入只读，不改源数据。

## 1. 目录

```text
code/shiguang/common/data-pipeline/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py          # CLI: clean-dedup-split(别名 data) / check / kappa / tests
├── pipeline.py      # 清洗、精确/近重复去重、time/group/random 切分、计数台账
├── checks.py        # 三类数据测试；pass/fail/skip
├── kappa.py         # raw agreement、Cohen's kappa
├── fixtures/        # 测试夹具（不是数据集）
├── tests/           # pytest 软件测试 + 数据测试
├── CHECKLIST.md
└── review-record.md
```

## 2. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/common/data-pipeline
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux（在仓库根执行）：

```bash
cd code/shiguang/common/data-pipeline
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。

## 3. 命令链与预期输出

默认参数都指向 `fixtures/` 夹具，可直接跑通：

```powershell
python main.py clean-dedup-split
python main.py check
python main.py kappa
python main.py tests
python -m pytest -q
python -m ruff check .
python -m compileall -q .
```

`clean-dedup-split` 的等价别名是 `data`（`python main.py data`）。

| 命令 | 做什么 | 输出 |
|---|---|---|
| `clean-dedup-split --input --contract --out-dir`（别名 `data`） | 清洗 → 精确去重 → 近重复去重 → 切分 | 默认写 `runs/fixture-output/{train,val,test,all_clean}.csv` 与 `ledger.json`；打印一行 `ledger: {...}` 与输出目录 |
| `check --input --contract [--out]` | 三类数据测试；`--input` 可以是文件或 `clean-dedup-split` 输出目录 | JSON：`schema` / `distribution` / `leakage` 各自 `status`（`pass`/`fail`/`skip`）、`reasons`、`skipped`，加 `rows`、`contract_roles`、`ok` |
| `kappa --pairs [--out]` | 两列双标表（`rater1`/`rater2`） | JSON：`n`、`categories`、`raw_agreement`、`p_e`、`kappa`、`contingency`、`marginals`、`note` |
| `tests` | 不依赖 pytest 的夹具自检 | JSON 摘要：`ledger`、三类检查 `status`、`kappa` 四值 |

退出码：`0` 成功（`check` 无 `fail`）；`1` 数据测试有 `fail`（`tests` 自检失败同）；`2` 参数/输入错误（文件不存在、契约缺 `split.seed`、时间列缺失等）。`skip` 不算失败，退出码仍为 `0`，但 JSON 的 `skipped` 会列出原因；`ok` 只表示没有 `fail`，不表示所有检查都执行过。

预期输出字段（不是预先填好的读数；实际值以你本机运行为准）：

```text
ledger: {"raw": <int>, "clean": <int>, "dedup_exact": <int>, "dedup_near": <int>,
         "dropped": {"clean": {...}, "exact_dedup": <int>, "near_dedup": <int>},
         "split": {"train": <int>, "val": <int>, "test": <int>},
         "final": <int>, "split_by": "time", "seed": 7, "near_dup_threshold": 0.7}
```

> 具体计数不写死在本 README 与正文里：夹具就是夹具，运行即得；本仓库 CI 跑的是 `pytest` 中的断言（对计数与状态），不是把读数写进书里。

## 4. 契约 `contract.json` 只做角色映射

字段（未列出的键视为未配置，不静默通过）：

| 键 | 作用 | 缺省/为 `null` 时 |
|---|---|---|
| `id_col` | 主键列，唯一性检查 | schema 唯一性检查 `skip` |
| `time_col` | 时间列，时间切分/时间顺序检查 | `time` 切分报错；时间顺序检查 `skip` |
| `group_col` | 分组列，group 切分/分组重叠检查 | `group` 切分报错；分组重叠检查 `skip` |
| `text_col` | 文本列，近重复去重/跨 split 近重复检查 | 近重复相关检查 `skip` |
| `label_col` | 标签列，标签分布/越界检查 | 标签分布检查 `skip` |
| `split_col` | split 列名，默认 `split` | 跨 split 检查 `skip` |
| `license_col`、`allowed_licenses` | 许可过滤 | 不清洗许可 |
| `required_cols`、`dtypes`、`allowed_values`、`allowed_labels` | schema 与取值检查 | 对应检查 `skip` |
| `drop_if_contains`、`thresholds.min_text_len` | 清洗丢弃条件 | 不丢 |
| `thresholds.max_missing_rate`、`min_rows_per_split`、`max_label_share` | 分布阈值 | 对应检查 `skip` |
| `thresholds.near_dup_threshold`、`shingle_k` | 近重复阈值与字符 shingle 长度（默认 5） | 近重复去重/检查 `skip` |
| `forbidden_features` | 禁止进入特征的列 | 特征泄漏检查 `skip` |
| `split.by`、`split.ratios`、`split.seed` | 切分方式、比例、种子 | **无默认**：缺 `by`/`ratios`/`seed` 直接报错退出 2 |

顺序固定：清洗 → 精确去重 → 近重复去重 → 切分；`fit` 类统计量只在 `train` 上计算由调用方保证（本最小实现不做特征拟合）。
`skip` 语义：角色或阈值缺失时输出 `skip` 与原因，不算通过；下游看 `skipped` 字段决定是否补配置。

## 5. 夹具说明（三处标注之一）

- `fixtures/fixture_events_pipeline.csv`：12 行手写行，泛化 ID `FX001–FX012`；包含空文本、PII 占位符、许可不明、精确重复、近重复 5 种注入，用于 `clean-dedup-split` 与 `check`。
- `fixtures/fixture_timestamp_leak.csv`：5 行，故意构造时间倒挂、跨 split 同文、跨 split 同组、禁止特征列，用于验证 `check` 变红（退出码 1）。
- `fixtures/fixture_double_label.csv`：10 行，两位标注员（`rater1`/`rater2`）的二分类双标，用于 `kappa`；为演算示例，不是真实标注结果（读数以 `python main.py kappa` 实际输出为准，本 README 不预填）。
- 以上都不是拾光集市数据集、不是教学数据集、不进 `docs/case-shiguang.md`、不用于业务读数。

## 6. 数据边界与未验证项

- 不读 `docs/case-shiguang.md` 中任何业务表；不写 `summary.json`；不发布到站点代码目录（`code/shiguang/common/published.txt` 只登记“公共模块已发布代码目录”，是否发布由后续发布流程决定）。
- 未验证项：本轮在 Windows 上按上面的命令运行过；macOS/Linux 与 CI 结果以实际 CI 为准（未在本机验证）。`ruff` 若未安装，`python -m ruff check .` 会报模块不存在，不影响 `main.py` 与 `pytest`。
- 本实现是教学最小版：字符 shingle Jaccard 对 `fixtures/` 规模做全量比较；大规模数据需 LSH/MinHash，见正文 L3 地图与后续专门章节。
- 写作时主流做法是“契约 + 台账 + 三类数据测试 + 数据卡”；工具与 API 请查最新官方文档（Python 标准库 `csv`/`json`/`hashlib`/`re`、`pytest`、`ruff` 官方文档）。

## 7. 文本语料与污染检查

文本语料场景的只读派生语料、切片清单与污染检查不包含在公共包 `main.py check` 的三类输出（schema、分布、泄漏）中；这套链由各章 wrapper 的《本章练习与验收》与对应目录 README 单独说明，命令与计数口径不与本节公共包混用。污染检查需要外部评测集或参考语料；没有时输出 `skip` 并写明原因，不能伪装成 `pass`。
