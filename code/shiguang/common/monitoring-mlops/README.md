# 公共 monitoring-mlops 最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_*` 与 `contract.json` 全部是**测试夹具，不是数据集；不用于业务读数/不作为案例数据引用**。`fixture_slo_alert_rules.json`、`fixture_alert_observations.json`、`fixture_drift_*.csv`、`fixture_quality_labels_delayed.json`、`fixture_mlops_bundle_*.json`、`fixture_incident_*.json`、`fixture_metrics*.csv` 另标**示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数**。文件头 `_notice`/`_example_notice` 与 README 同步标注；夹具使用泛化前缀 `MX`，不使用 `SP`/`O`/`KB`/`E`/`EV`/`PV`/`IP` 等已登记前缀。

本目录是方向册公共章《监控与 MLOps》的最小共享代码：结构化日志与 Trace/Span 还原、指标窗口聚合与分位、SLO 错误预算与告警规则判定、漂移与数据质量检查、MLOps 门禁与事故复盘校验。Python 3.12；核心只用标准库，开发依赖 `pytest`、`ruff`；CPU-only、离线、无 API key；**不联网、不调用任何 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不启动真实服务、不访问云服务**；输入只读，不改源夹具。

## 1. 目录

```text
code/shiguang/common/monitoring-mlops/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py            # CLI: trace / metrics / alerts / drift / gate / incident
├── common.py          # 错误类型、JSON/JSONL/CSV 读取、契约校验、报告格式、分位
├── trace_logs.py      # 日志字段校验、Trace 树重组、关键路径、Token/工具调用、首个错误 Span
├── metrics.py         # 指标窗口聚合、分位、成功率/错误率/超时率、窗口缺口
├── alerts.py          # SLO 错误预算、告警规则状态（ok/pending/firing/resolved/skip）、静默与去重
├── drift.py           # PSI、缺失率变化、未见过类别、分位变化、小样本跳过、延迟标签
├── mlops_gate.py      # 数据卡/模型卡/评测门/回归门/复现清单/版本一致校验
├── incident_review.py # 事故时间线、证据引用、根因、缓解/回滚、行动项校验
├── fixtures/          # 测试夹具（不是数据集）
├── tests/             # pytest 软件测试
├── _selfcheck.py      # 可选：不依赖 pytest/ruff 的标准库自检脚本
├── run_checks.sh      # 可选：本地一键跑工程门与六个子命令（bash）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 安装与运行（Windows PowerShell 与 bash）

在仓库根执行。PowerShell：

```powershell
cd code/shiguang/common/monitoring-mlops
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/common/monitoring-mlops
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。以下命令都在 `code/shiguang/common/monitoring-mlops/` 下执行，路径按 cwd 写清。

## 3. 命令链与预期输出字段

`--contract` 默认指向 `fixtures/contract.json`；**输入/规则/漂移/门禁/事故夹具必须由命令显式给出**（不提供默认场景，不内置阈值、SLO、窗口、分桶或 seed）：

```powershell
python main.py trace --logs fixtures/fixture_logs_ok.jsonl
python main.py trace --logs fixtures/fixture_logs_broken.jsonl
python main.py metrics --input fixtures/fixture_metrics.csv
python main.py metrics --input fixtures/fixture_metrics_gappy.csv
python main.py alerts --rules fixtures/fixture_slo_alert_rules.json --observations fixtures/fixture_alert_observations.json
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_shift.csv
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_small_sample.csv
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv --labels fixtures/fixture_quality_labels_delayed.json
python main.py gate --bundle fixtures/fixture_mlops_bundle_ok.json
python main.py gate --bundle fixtures/fixture_mlops_bundle_bad.json
python main.py incident --incident fixtures/fixture_incident_ok.json
python main.py incident --incident fixtures/fixture_incident_bad.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

每个子命令都支持 `--contract <path>` 与 `--out <path>`（把结果 JSON 写到该路径，同时打印到标准输出）。

| 命令 | 读什么 | 关键输出字段 | 退出码语义 |
|---|---|---|---|
| `trace --logs <jsonl>` | JSONL 日志（每行一个 Span/结构化日志） | `traces`（`trace_id`、`request_id`、`status`、`root_ms`、`critical_path_ms`、`critical_path_span_ids`、`uncovered_wait_ms`、`tokens`、`tool_calls`、`first_error_span`、`spans`）、`trace_count`、`error_trace_count`、`checks` | 正常 0；缺字段/非法状态/时间戳或时长错误/孤立 Span/时钟倒退 1；空日志 `skip` 1；缺文件/契约 2 |
| `metrics --input <csv> [--params <json>]` | 指标 CSV（`ts`、`service`、`metric`、`value`；窗口与分位在 CSV 头 `# params: {...}` 或 `--params` 给出） | `rows`、`window_seconds`、`percentile_method`、`params_source`、`window_count`、`windows`（`service`、`bucket_index`、`window_start`/`end`、`metrics` 的 `count`/`sum`/`mean`/`min`/`max`/`percentiles`、`derived` 的 `request_total`/`success_rate`/`error_rate`/`timeout_rate`）、`gaps`、`checks` | 正常 0；缺列/非法行/窗口缺口 1；缺参数、非法窗口/分位或文件缺失 2 |
| `alerts --rules <json> --observations <json>` | SLO 与告警规则夹具 + 观测夹具（`observations`、`slo_observations`） | `rules`（`rule_id`、`slo_id`、`state`、`transitions`、`last_point`、`silenced`、`notification`（`notify`/`none`/`suppressed_by_silence`/`suppressed_by_dedup`）、`reason`）、`slos`（`status`、`bad_rate`、`allowed_bad_rate`、`error_budget_consumed`、`error_budget_remaining`、`budget_exhausted`）、`deduplicated`、`checks` | 正常 0；firing/错误预算耗尽/观测不足 1；缺规则字段或 SLO 字段、非法阈值/比较符/严重级 2 |
| `drift --baseline <csv> --current <csv> [--params <json>] [--labels <json>]` | 基线/当前特征 CSV（分桶、阈值、最小样本数、分位在基线头 `# params: {...}` 或 `--params` 给出）+ 可选延迟标签夹具 | `features`（`feature`、`bin_type`、`status`、`psi`、`null_rate_delta`、`unseen_category_rate`、`quantile_shift`、`bin_details`、`reason`）、`review_required`、`label_quality`（`status`、`coverage`、`delayed`、`missing`、`not_yet_arrived`、`reason`）、`checks` | 未漂移但缺标签 `ok_with_skip` 1；漂移或 `review_required` 1；小样本 `skip` 1；缺列/特征列缺失 1；缺参数或分桶非法 2 |
| `gate --bundle <json>` | 门禁夹具（`version`、`data_card`、`model_card`、`eval_gate`、`regression_gate`、`repro_manifest`、可选 `notes`） | `sections_checked`、`failed_sections`、`blocking_statuses`、`gate_passed`、`checks`、`failed`、`skipped` | 全通过 0；缺段/缺字段/占位值/回归门非 `pass`/版本指针不一致（含 `repro_manifest` 的 `code_commit`、`data_version`）1；缺契约或契约缺段 2 |
| `incident --incident <json>` | 事故记录（`incident_id`、`severity`、`detected_at`、`evidence_refs`、`timeline`、`impact`、`root_cause`、`mitigation`、`rollback`、`action_items`、可选 `lessons`） | `incident_id`、`completeness`、`checks`、`failed`、`skipped` | 完整 0；记录缺必需字段或时间线倒序/缺证据/根因无证据/行动项缺负责人或验证 1；缺文件/非法 JSON/缺契约 2 |

退出码：`0` 仅当 `status="ok"`（全部检查通过）；`1` 任一检查 `fail`，或 `status` 为 `ok_with_skip`/`skip`（**跳过不算通过**）；`2` 参数、输入文件或契约错误（文件不存在、JSON/JSONL 非法、契约缺段/缺字段、规则或参数缺失/越界等）。`skip` 必须带 `reason`；`ok_with_skip` 与 `skip` 的退出码同样为 1。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。每个结果都带 `note: 测试夹具，不是数据集；不用于业务读数/不作为案例数据引用`。README 不预填读数；实际输出以本机运行为准。

## 4. 契约 `contract.json`

契约只做字段、允许值与规则配置，不提供默认阈值、SLO、窗口、分桶或 seed；各段缺失、缺字段或规则无效时直接报错退出 2：

| 段 | 作用 |
|---|---|
| `trace` | `required_fields`、`nullable_fields`、`allowed_levels`、`allowed_status`、`error_status_values`、`optional_fields`、`timestamp_format`（仅 `iso8601_utc_z`）、`root_parent_value` |
| `metrics` | `required_columns`、`optional_columns`、`metric_roles`（指标名/服务列/请求/成功/错误/超时/延迟的映射）、`allowed_metric_names`、`percentile_method`（仅 `nearest_rank`）、`params_required` |
| `alerts` | `required_rule_fields`、`required_slo_fields`、`required_observation_fields`、`allowed_severities`、`allowed_comparators` |
| `drift` | `required_columns`、`required_param_keys`、`supported_bin_types`、`drift_metric`（仅 `psi`）、`supported_metrics`、`optional_label_fields` |
| `gate` | `required_sections`、`sections`（各段 `required_fields`）、`optional_sections`、`allowed_gate_status`、`blocking_gate_status`（`fail`/`skip`/`missing` 均阻断）、`version_linkage_fields`、`placeholder_values` |
| `incident` | `required_fields`、`allowed_severities`、`allowed_evidence_types`、`nested_fields`（时间线/证据/影响/根因/缓解/回滚/行动项字段）、`optional_fields`（`lessons`） |

## 5. 夹具与缺陷注入

| 夹具 | 用途 |
|---|---|
| `fixture_logs_ok.jsonl` | 两条 trace：一条全成功；一条工具先超时后重试成功，根 Span 标错误，首个错误 Span 指向超时的工具 Span |
| `fixture_logs_broken.jsonl` | 缺 `span_name`、孤立 Span、非法时间戳、`end_ts` 早于 `start_ts`、非法 `status`、子 Span 超出父 Span 时间范围 |
| `fixture_metrics.csv` | 两个 60 秒窗口，含请求/成功/错误/超时计数与延迟样本（窗口与分位写在 `# params`） |
| `fixture_metrics_gappy.csv` | 第 0 与第 2 个窗口有样本、第 1 个窗口缺失，触发窗口缺口 |
| `fixture_slo_alert_rules.json` | 两个 SLO、四条规则：错误率规则、P95 延迟规则、同 `dedup_key` 的静默重复规则、观测跨度不足的工具超时规则 |
| `fixture_alert_observations.json` | 规则观测序列与 SLO 观测（total/bad）；用于演示 pending→firing、静默、去重、观测不足 `skip` 与错误预算 |
| `fixture_drift_baseline.csv` | 基线特征表与 `# params`（特征列、分桶、PSI/缺失/未见过类别/分位阈值、`min_samples`、`empty_bin_epsilon`） |
| `fixture_drift_current_ok.csv` | 未漂移当前表（分桶与基线一致、无缺失、无未见过类别） |
| `fixture_drift_current_shift.csv` | 漂移当前表（金额集中、1 个缺失、渠道出现未见过类别 `marketplace`） |
| `fixture_drift_small_sample.csv` | 4 行小样本，低于 `min_samples`，漂移检查整体 `skip` 并写原因 |
| `fixture_quality_labels_delayed.json` | 延迟标签：覆盖率 0.7 低于 `min_label_coverage`，含延迟、未到达与缺失标签，质量检查 `skip` |
| `fixture_mlops_bundle_ok.json` | 正常门禁包：数据卡、模型卡、评测门、回归门 `pass`、复现清单、版本段一致、可选 `notes` |
| `fixture_mlops_bundle_bad.json` | 缺陷门禁包：数据卡缺 `schema_version`、模型卡版本不一致、评测门版本不一致、回归门 `skip`、复现清单缺命令且 `data_version` 与版本段不一致、版本段占位值 |
| `fixture_incident_ok.json` | 正常事故记录：时间线升序且引用证据、根因有证据、缓解/回滚有动作/时间/结果、行动项含负责人/截止/验证、含 `lessons` |
| `fixture_incident_bad.json` | 缺陷事故记录：严重级非法、时间线倒序且缺字段、引用未登记证据、根因无证据、缓解缺时间、行动项缺负责人/验证、无 `lessons` |

改夹具副本即可观察门禁从通过变失败：如把日志里的 `span_name` 删掉、把第二个指标窗口删掉、把回归门状态改成 `skip`、把行动项的 `owner` 删掉、把漂移夹具的 `edges` 改成非升序。**不要改 `fixtures/` 源文件**；册内演练请复制到自己的 `out/` 目录再改。

校验口径补充：

- `mlops_gate.py` 校验 `repro_manifest` 的 `command`、`result_path`、`seed`、`code_commit`、`data_version` 与版本段一致；`fixture_mlops_bundle_bad.json` 的 `repro_manifest.data_version` 与 `version.data_version` 不一致，会进入 `repro_manifest_linkage` 失败项。
- `alerts.py` 去重后未保留首条的活跃规则，`notification` 标为 `suppressed_by_dedup`；静默规则仍为 `suppressed_by_silence`；抑制（Inhibition）只点名、不实现。

## 6. 数据边界、owner 与未验证项

- 本目录是公共源：册内示例（`code/shiguang/track-c/c05/` 及 A15/B13 后续目录）只读调用本包或读取本包夹具到自己的 `out/` 副本，**不改本包定义与夹具源**；需要改共享契约或新增子命令时走“公共源修改请求”。
- 不读 `docs/case-shiguang.md` 业务表；不新增数据事实、ID、schema、seed 或 gold；不引用基础册任何读数。
- `trace` 只看日志字段与 Span 结构，不代表真实 APM 或追踪平台；`metrics` 只做软件统计汇总，不衡量模型质量；`alerts` 的阈值/SLO/窗口全部来自夹具，不代表平台告警或真实承诺；`drift` 的阈值和分桶来自夹具，不代表真实分布结论；`gate` 只校验门禁记录与工件完整性，不重跑评测、不计算模型指标；`incident` 只校验事故记录字段与一致性。
- 未验证项：本机 `pytest`/`ruff`/`compileall` 与六个子命令的实跑结果见 `RUNS.md`；macOS/Linux 实机未验证；真实 APM/日志平台/追踪/告警/托管 MLOps 与 GPU 监控属 L3 地图范围，未实现、未验证。

写作时主流做法是用结构化日志 + 指标 + 分布式追踪回答“发生了什么、哪里慢、哪里错”，用 SLI/SLO/错误预算与带 `for`、恢复条件和 runbook 的告警规则管理运行，用事故复盘与回滚证据沉淀行动项，用数据卡/模型卡/评测门/回归门/复现清单把数据、训练、评测、上线与监控连成闭环；工具与产品 2–3 年一变，请查最新官方文档。
