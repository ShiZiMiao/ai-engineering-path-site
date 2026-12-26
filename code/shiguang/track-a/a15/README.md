# A15 监控与 MLOps：编排演练、缺陷副本、service-review 9 项检查与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/monitoring-mlops/fixtures/` 的日志、指标、告警规则、漂移表、门禁包与事故记录夹具都是**测试夹具，不是数据集；不用于正文读数、不作为案例数据引用**；SLO、阈值、窗口、分桶是**示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数**。本目录不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key；不改公共夹具源与 `contract.json`。

本目录是方向 A 第 15 章（A15）《监控与 MLOps》的 A 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/monitoring-mlops/`；本目录只做四件 A 侧的事：

1. **六阶段编排**（`observability_review.py --mode run`）：只读调用公共模块六个子命令（`trace`、`metrics`、`alerts`、`drift`、`gate`、`incident`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`observability_review.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本并逐项运行，观察 `fail` / `ok_with_skip` / `skip` 都以退出码 1 收口；不改公共夹具源；
3. **A 侧主线演练**（`observability_review.py --mode service-review`）：把日志、指标、告警、事故与门禁夹具复制到 `out/service_review/`，按 **9 项检查**运行并写出 `out/service_review/summary.json`；只依据公共子命令的 `status` 给出建议动作，不重造判定，不调整阈值；
4. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 A 侧 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `a15/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- L1/L2 不调用真实 APM/日志/追踪/告警/MLOps 平台，不联网、不要求 Docker、不使用 GPU；真实平台属 L3 地图，未实现、未验证。
- 不调用 A12 回归门禁脚本，也不复制 B13 `mlops_review.py` / C5 `monitoring_drill.py`；只按正文与本文档的文字分工说明“badcase 按 A12 回流、再发布走 A13 发布门、降级/量化版本先过 A14 与 A12 回归门”。
- 按名称回链 A2 检索与向量库、A3 Agent 工具调用与重试、A5 `request_id`/`/healthz`/结构化日志、A10 成本与 P50/P95、A11 数据管道与数据卡、A12 评测协议/回归门禁/复现清单、A13 发布门禁/回滚清单/日志字段、A14 性能基准/降级阶梯/回滚条件；不重跑 A2/A12 评测、不改 A1–A14 读数。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-a/a15
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a15` 目录执行（默认参数指向公共模块 `../../common/monitoring-mlops/fixtures/` 的测试夹具）：

```powershell
python observability_review.py --mode run
python observability_review.py --mode run --stages trace,metrics,gate,incident
python observability_review.py --mode defects
python observability_review.py --mode service-review
python observability_review.py --mode service-review --keep-service-review
python observability_review.py --mode run --stages gate --bundle out/service_review/fixture_mlops_bundle_ok.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/monitoring-mlops/fixtures/...`（从 `a15` 出发：`track-a/a15` → `shiguang` → `common`）。`observability_review.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-a/common/...`。

**`service-review` 9 项检查清单**（`--mode service-review` 写 `out/service_review/summary.json`）：

| check_id | 子命令 | 副本文件 | 预期 |
|---|---|---|---|
| `trace_ok` | `trace` | `fixture_logs_ok.jsonl` | `ok` |
| `trace_broken` | `trace` | `fixture_logs_broken.jsonl` | `fail` |
| `metrics_ok` | `metrics` | `fixture_metrics.csv` | `ok` |
| `metrics_gappy` | `metrics` | `fixture_metrics_gappy.csv` | `fail` |
| `alerts_default` | `alerts` | `fixture_slo_alert_rules.json` + `fixture_alert_observations.json` | `fail`（两条 `firing`：`MX-rule-error-rate` 与静默的 `MX-rule-error-rate-duplicate`；`MX-rule-tool-timeout` 为 `skip`） |
| `incident_ok` | `incident` | `fixture_incident_ok.json` | `ok` |
| `incident_bad` | `incident` | `fixture_incident_bad.json` | `fail` |
| `gate_ok` | `gate` | `fixture_mlops_bundle_ok.json` | `ok` |
| `gate_bad` | `gate` | `fixture_mlops_bundle_bad.json` | `fail` |

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python observability_review.py --mode run`：退出码 1，`status="fail"`；`summary` 为 6 阶段；`trace`、`metrics`、`gate`、`incident` 为 `ok`；`alerts` 为 `fail`（两条 `firing`：`MX-rule-error-rate` 与静默的 `MX-rule-error-rate-duplicate`；`MX-rule-tool-timeout` 为 `skip`）；`drift` 为 `ok_with_skip`（`label_quality_status="skip"`，**退出码 1**）。**退出码 1 是“有检查未通过”的预期信号，不是命令跑坏**；退出 2 是参数、输入、契约错误或公共模块缺失（子阶段缺文件时输出汇总 JSON `status="error"`；汇总前报错则只打 `input_error:`，见下文两层口径）。
- `python observability_review.py --mode run --stages trace,metrics,gate,incident`：退出码 0，`status="ok"`；`trace` 阶段 `trace_count=2`、`error_trace_count=1`、`first_error_spans` 含 `MX-s2-05`；`metrics` 阶段 `window_count=2`；`gate` 阶段 `gate_passed=true`；`incident` 阶段 `status=ok`。
- `python observability_review.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；`trace`、`metrics`、`alerts`、`drift`、`gate`、`incident` 均按预期非 0 退出（`alerts` 副本内容同默认：两条 `firing`、一条 `skip`）；总体 `status="fail"`、退出码 1。
- `python observability_review.py --mode service-review`：副本写入 `out/service_review/` 并写 `summary.json`；`trace_ok`、`metrics_ok`、`incident_ok`、`gate_ok` 为 `ok`，其余 5 项为 `fail`；总体 `status="fail"`、退出码 1；`summary` 为 `total=9`、`ok=4`、`fail=5`。
- `--mode service-review --keep-service-review`：不重写 `out/service_review/`，直接复用已有副本（包含手工改动）；副本缺任何一个时退出码 2（stderr 打 `input_error:`，无汇总 JSON）。
- `--mode run --keep-service-review`：按参数错误处理，stderr 输出 `input_error:`，退出码 2，无汇总 JSON。
- 改副本后用单阶段重跑：trace 用 `--logs`、metrics 用 `--metrics`、alerts 用 `--rules` + `--observations`、drift 用 `--baseline` + `--current`、incident 用 `--incident`、gate 用 `--bundle`，例如 `python observability_review.py --mode run --stages gate --bundle out/service_review/fixture_mlops_bundle_ok.json`；改完副本**不要重跑 `--mode service-review`**（会覆盖你的改动）。复制副本示例（PowerShell，先确保 `out/` 存在）：`New-Item -ItemType Directory out -Force`（或先跑 `--mode service-review`/`--mode defects` 生成 `out/`）；`Copy-Item ../../common/monitoring-mlops/fixtures/fixture_incident_bad.json out/incident_try.json` 看红，对照正常夹具补证据看绿；`Copy-Item ../../common/monitoring-mlops/fixtures/fixture_mlops_bundle_ok.json out/bundle_try.json`；用 `--stages incident --incident out/incident_try.json` 或 `--stages gate --bundle out/bundle_try.json` 单阶段重跑。
- 退出码两层口径：
  - 公共 `main.py`：正常/失败输出 JSON `status`（`ok`/`ok_with_skip`/`skip`/`fail`）并返回 0/1；参数、输入、契约错误走 stderr `error:` + 退出 2（**没有** JSON `status="error"`）。
  - `observability_review.py` 分两种退出 2：① 某个子阶段（如 `--logs` 缺文件）返回 2 时，**输出汇总 JSON**（`status="error"`）、退出 2，**不打印** `input_error:`；② 未知阶段、`--keep-service-review` 与 `--mode run` 混用、公共模块缺失、`--keep-service-review` 时副本缺失等在汇总前就报错的情况，向 stderr 打 `input_error:`、退出 2、**无汇总 JSON**。汇总 JSON 的 `status` 为 `ok`（退 0）、`ok_with_skip`/`skip`/`fail`（退 1）、`error`（退 2）。
- `pytest`：六阶段汇总、缺陷副本不改公共源、`service-review` 9 项结果与建议动作、缺失输入退出 2、相对路径按调用者 cwd 解析、`--keep-service-review` 语义、单阶段重跑；`tests/test_practice.py` 的 4 个练习用例未实现时自动 skipped（未实现不是环境问题）。
- 读者复跑在本机看到的结果请记在自己的一份运行记录里（例如把本文件同目录的 `RUNS.md` 复制到 `out/my-runs.md`，填本机实跑结果与未验证的 L3 项），不要修改仓库里的 `RUNS.md` 与 `review-record.md`。

## 3. 与公共模块及 A12/A13/A14 的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| Trace 还原、指标聚合、SLO/告警、漂移/质量、门禁、事故复盘 | `common/monitoring-mlops/{trace_logs,metrics,alerts,drift,mlops_gate,incident_review}.py` | 只读调用，不重复实现 |
| 缺陷副本与 service-review 副本构造、9 项检查、汇总与退出码 | — | `observability_review.py` |
| 评测协议、回归门禁、复现清单（A12） | `common/evaluation/` | 不调用、不修改；只写“badcase 按 A12 回流、降级/量化版本先过 A12 回归门”的分工 |
| 发布门禁与回滚清单（A13） | `common/docker-linux/` 与 `a13/` | 不调用、不修改；只写“再发布走 A13 发布门”的分工 |
| 性能基准、降级阶梯、回滚条件（A14） | `common/inference-deploy/` 与 `a14/` | 不调用、不修改；回滚条件只回链 |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_a_symptom(symptom)`：按症状返回首查方向（`id_and_sampling`、`propagation_and_parent`、`clock_window_sampling`、`rules_dedup_silence`、`threshold_window_observations`、`recovery_notification`、`version_and_config`、`schema_window_samples_bins`、`label_coverage_delay_proxy`、`version_linkage`、`regression_gate_not_pass`）；未知 symptom 抛 `ValueError`。
2. `alert_rule_gaps(rule)`：按公共 `alerts` 规则要素检查缺项，返回缺项列表（空列表表示齐全）；缺字段、类型/范围非法或 `recovery_condition` 缺项都列入。
3. `error_budget(slo_observation, target)`：按 `bad`/`total` 与 SLO 目标算 `bad_rate`、`allowed_bad_rate`、`error_budget_consumed`、`error_budget_remaining`、`budget_exhausted`，保留 6 位小数；`total` 非正、`bad` 越界或 `target` 不在 `(0, 1)` 抛 `ValueError`。
4. `should_rollback_first(site)`：输入现场条件（`impact_expanding`、`has_rollbackable_change`、`clues_narrowed`、可选 `rollback_ready`）→ 返回 `"rollback_first"` 或 `"locate_first"`；缺必需字段或非布尔值抛 `ValueError`。

`tests/test_practice.py` 的四个用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录是 A15 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义、公共夹具源、A1–A14 与读数。
- 不重讲基础册第 13/47/50/58/62 章同层；不展开 A11 清洗/标注、A12 评测方法、A13 镜像/反代/CI、A14 基线/降级演练、A16 合规。
- 不把静态校验或夹具回放说成真实平台监控、模型评测或线上读数；L3 真实 APM/日志/追踪/告警/托管 MLOps/GPU 监控只给地图并标“未验证”。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实平台；工程门（`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`）与 `scripts/build_track_common.py --check` 的运行记录见 `RUNS.md`。`RUNS.md` 与 `review-record.md` 是作者的运行与审查记录，读者复跑后把结果记到自己的副本（如 `out/my-runs.md`）。
- 写作时主流做法：用结构化日志加 Trace ID/Span 串调用链、用指标与 SLO 驱动告警、用分布与质量代理指标看漂移、用数据卡/模型卡/复现清单串起门禁与回滚闭环；工具 2–3 年一变，请查最新官方文档：OpenTelemetry <https://opentelemetry.io/>；Prometheus <https://prometheus.io/>；Grafana <https://grafana.com/>；MLflow <https://mlflow.org/>。
