# 共享评测最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_classification.csv`、`fixture_regression.csv`、`fixture_ranking.csv`、`fixture_dual_labels.csv`、`fixture_predictions_v1_v2.csv`、`fixture_baseline.json`、`fixture_candidate.json`、`fixture_candidate_degraded.json` 与 `contract.json` 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。数据夹具以 `fixture_` 开头，`contract.json` 为契约配置；文件头注释、正文首次出现处两处标注；ID 用泛化前缀 `FX`、`QX`、`FXR`，不使用 `SP`/`O`/`KB`/`E`/`EV`/`PV` 等已登记前缀；不写入任何 `summary.json`，不作为验收 gold。

本目录是方向 B/C 共用公共章《评测体系》的最小共享代码：分类/回归/排序/偏好指标、双标一致率与 Cohen's kappa、Wilson 与配对差值 bootstrap 区间、可靠性分箱与 ECE、模型能力回归门禁、构造桩 judge（确定性测试替身，不是真实 LLM）。**本目录不提供生成评测检查器、主指标 + 护栏指标/汇总口径的自定义加权汇总或污染/泄漏检查命令**；公共核心正文中的“主指标 + 护栏指标/汇总口径”只作为协议术语，册内练习可用自定义规则。Python 3.12；核心只用标准库，不联网、不用 GPU、无 API key；输入只读，不改源数据。

## 1. 目录

```text
code/shiguang/common/evaluation/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py          # CLI: metrics / agreement / interval / calibration / gate / judge
├── metrics.py       # 分类/回归/排序/偏好指标；契约与夹具读取
├── agreement.py     # raw agreement、Cohen's kappa
├── intervals.py     # Wilson 区间、配对差值 bootstrap（显式 seed）
├── calibration.py   # 可靠性分箱、ECE、Brier
├── gate.py          # baseline vs candidate 回归门禁（退化非零退出）
├── judge_stub.py    # 确定性 stub judge（测试替身，不是真实 LLM）
├── fixtures/        # 测试夹具（不是数据集）
├── tests/           # pytest 软件测试与数据测试
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/common/evaluation
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux（在仓库根执行）：

```bash
cd code/shiguang/common/evaluation
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。

## 3. 命令链与预期输出

默认参数都指向 `fixtures/` 夹具，可直接跑通：

```powershell
python main.py metrics --task classification
python main.py metrics --task regression
python main.py metrics --task ranking
python main.py metrics --task preference
python main.py agreement
python main.py interval
python main.py calibration
python main.py gate
python main.py judge
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 做什么 | 输出（JSON，字段） |
|---|---|---|
| `metrics --task classification --input --contract [--out]` | 分类指标（阈值来自契约） | `task`、`n`、`threshold`、`confusion`（tp/fp/tn/fn）、`metrics`（accuracy/precision/recall/f1/roc_auc）、`unavailable`（无定义项及原因）、`subgroups`（按 `group_col` 切片；低于 `min_support` 的组为 `skip` 并写原因） |
| `metrics --task regression` | 回归指标 | `metrics`（mae/rmse/r2/mape）、`unavailable`（MAPE 遇 0 时 `null` + 原因）、`units` |
| `metrics --task ranking` | 排序指标 | `k`、`queries`、`metrics`（recall_at_k/mrr/ndcg_at_k）、`per_query`；Recall@K 与 NDCG@K 按 `thresholds.k` 截断，**MRR 不按 K 截断**（在整个返回列表找首个相关位置） |
| `metrics --task preference` | 成对偏好 | `n`、`counts`（v1/v2/tie）、`metrics`（含 tie 与非 tie 两种胜率口径） |
| `agreement --input --contract [--out]` | 双标一致性 | `n`、`raw_agreement`、`p_e`、`kappa`、`disagreements`、`contingency`、`marginals`；`p_e≈1` 时 `kappa=null` 且 `status=skip` |
| `interval --input --contract [--out]` | 区间估计 | `systems`（各系统 rate 与 `wilson_low`/`wilson_high`）、`paired`（point、ci_low、ci_high、b_only、c_only、bootstrap_seed、bootstrap_iters） |
| `calibration --input --contract [--out]` | 校准读数 | `n`、`n_bins`、`bins`（count、mean_score、positive_rate；空箱 `skip`）、`empty_bins`、`ece`、`brier` |
| `gate --baseline --candidate --contract [--out]` | 模型能力回归门禁 | `status`（pass/fail/skip）、`checks`、`degraded`、`skipped` |
| `judge --input --contract [--out]` | 构造桩 judge | `n`、`stub_ab_vs_human`、`stub_ba_vs_human`（各自含 raw_agreement/p_e/kappa）、`order_flip_count`、`order_flip_rate` |

退出码：`0` 成功（含只有 `skip`）；`1` `gate` 任一指标退化超容差（或 `agreement` 显式 fail）；`2` 参数/输入/契约错误（文件不存在、契约缺角色或阈值、缺 `bootstrap_seed`、输入不是合法 0/1 或数值等）。`skip` 不算失败，但 JSON 的 `skipped` 或 `unavailable` 会列出原因；`ok` 只表示没有 `fail`，不表示所有检查都执行过。

预期输出结构（不是预先填好的读数；实际值以你本机运行为准）：

```text
{"task": "classification", "status": "ok", "n": <int>, "threshold": <float>,
 "confusion": {"tp": <int>, "fp": <int>, "tn": <int>, "fn": <int>},
 "metrics": {"accuracy": <float|null>, "precision": ..., "recall": ..., "f1": ..., "roc_auc": ...},
 "unavailable": {...}}
```

> 具体读数不写死在本 README 与正文里：夹具就是夹具，运行即得；CI 跑的是 `pytest` 中的断言与边界，不是把读数写进书里。

## 4. 契约 `contract.json` 只做角色映射与阈值/容差/seed 配置

字段（未列出的键视为未配置，不静默通过）：

| 键 | 作用 | 缺省/为 `null` 时 |
|---|---|---|
| `id_col` | 记录 ID 列（说明用） | 不影响指标 |
| `label_col` | 标签列：分类 0/1、回归实际值、排序相关性分档 | 对应指标报错退出 2 |
| `score_col` | 分数列：分类分数、回归预测值、校准预测概率 | 对应指标报错退出 2 |
| `group_col` | 切片分组列 | 不计算切片 |
| `time_col` | 时间列（说明用） | 不影响本最小实现 |
| `query_col`、`rank_col` | 排序的查询列与排序位置列 | 排序指标报错退出 2 |
| `annotator_cols` | 双标表两位标注员的列名（如 `["rater_jia","rater_yi"]`） | 一致率报错退出 2 |
| `human_choice_col`、`preference_cols` | 成对偏好的人工首选列与两个候选文本列 | 偏好指标报错退出 2 |
| `paired_cols` | 配对比较的两个系统通过标记列（`[A, B]`） | 区间估计报错退出 2 |
| `allowed_values` | 各枚举列的合法取值 | 对应校验报错退出 2 |
| `thresholds.classification_threshold` | 分类阈值 | 报错退出 2 |
| `thresholds.k` | 排序截断 K（正整数） | 报错退出 2 |
| `thresholds.z`、`bootstrap_seed`、`bootstrap_iters`、`confidence_level` | Wilson 的 z、bootstrap 的 seed/次数/置信水平 | 缺 seed 或次数报错退出 2；无默认值 |
| `thresholds.n_bins` | 校准分箱数 | 报错退出 2 |
| `thresholds.min_support` | 切片最低样本数 | 缺省时切片输出 `skip` 并写原因 |
| `gate_tolerances` | 各指标允许退化幅度 | 缺整组报错；缺单个指标则该指标 `skip` 并写原因 |
| `higher_is_better` | 各指标方向（`true`=越大越好） | 缺整组报错；缺单个指标则该指标 `skip` 并写原因 |

`skip` 语义：角色或阈值/容差缺失时输出 `skip` 或 `unavailable` 与原因，不算通过；下游看 `skipped`/`unavailable`/`status` 决定是否补配置。没有默认 seed、切分或阈值。

## 5. 夹具说明（三处标注之一）

- `fixtures/fixture_classification.csv`：16 行手写行，泛化 ID `FX001–FX016`，含 `label`/`score`/`group_code`/`event_time`；用于分类指标、可靠性分箱与 `min_support` 切片规则。G2 只有 4 行，低于 `min_support=5`，切片为 `skip`。
- `fixtures/fixture_regression.csv`：10 行，`label` 为实际值、`score` 为预测值，用于回归指标；MAPE 零值边界在 `tests/` 用内存行覆盖。
- `fixtures/fixture_ranking.csv`：15 行、3 个查询（`QX01–QX03`）、每查询 5 个位置，`label` 是 0–3 相关性分档，用于排序指标。
- `fixtures/fixture_dual_labels.csv`：20 行，标注员“甲/乙”，取值 `v1/v2/tie`，用于一致率与 kappa；构造演算示例，不是真实标注结果。
- `fixtures/fixture_predictions_v1_v2.csv`：20 行，含配对 0/1 通过标记（`sys_v1`/`sys_v2`）、人工首选（`human_choice`）与两段构造文本（`v1_text`/`v2_text`，不是真实模型输出），用于区间估计、成对偏好与构造桩 judge。
- `fixtures/fixture_baseline.json`、`fixture_candidate.json`、`fixture_candidate_degraded.json`：门禁用的指标报告夹具；`fixture_candidate_degraded.json` 注入 `f1` 退化，用于验证 `gate` 变红（退出码 1）。
- 以上都不是拾光集市数据集、不是教学数据集、不进 `docs/case-shiguang.md`、不用于业务读数。

## 6. 构造桩 judge 的边界

`judge_stub.py` 按固定 rubric（格式 2 分、要点行每条 1 分上限 3 分、长度 20–120 字符 1 分）对文本确定性打分，并可切换 `position_bias`/`length_bias` 演示顺序翻转与长度偏差。它**是测试替身，不是真实 LLM，不产出模型能力结论**，不调用任何 API；真实 LLM-as-judge 只在正文 L3 地图中提及且标注“未验证”。

## 7. 数据边界与未验证项

- 不读 `docs/case-shiguang.md` 中任何业务表；不写 `summary.json`；不发布到站点代码目录（`code/shiguang/common/published.txt` 只登记“公共模块已发布代码目录”，是否发布由后续发布流程决定）。
- 册内示例（`code/shiguang/track-b/b02/`、`code/shiguang/track-c/c02/`）只读调用本公共包，不改本包定义与夹具。
- 未验证项：上一轮（2026-12-23）调度方已实跑 `pytest`/`ruff`/`compileall` 与 `main.py` 各子命令并回填 `RUNS.md`；本轮新增 `test_mrr_is_not_truncated_by_k` 与文档修改后，`pytest`（预计 21 passed）、`ruff`、`compileall` 待调度方复跑更新 `RUNS.md`；macOS/Linux 与 CI 结果以实际 CI 为准（未在本机验证）。
- 本实现是教学最小版：bootstrap 为百分位法、校准为等宽分箱；大规模评测需换更稳的区间与流式统计，见正文 L3 地图与官方文档。
- 写作时主流做法是“固定评测集 + 协议 + 基线 + 区间 + 回归门禁”；工具与 API 请查最新官方文档（Python 标准库 `csv`/`json`/`math`/`random`/`argparse`、`pytest`、`ruff` 官方文档）。
