# C5 监控与 MLOps：串场演练、缺陷副本演练与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/monitoring-mlops/fixtures/` 的日志、指标、告警规则、漂移表、门禁包与事故记录夹具都是**测试夹具，不是数据集；不用于正文读数、不作为案例数据引用**；SLO、阈值、窗口、分桶是**示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数**。本目录不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key。

本目录是方向 C 第 5 章（C5）《监控与 MLOps》的 C 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/monitoring-mlops/`；本目录只做三件 C 侧的事：

1. **串场演练**（`monitoring_drill.py --mode run`）：只读调用公共模块六个子命令（`trace`、`metrics`、`alerts`、`drift`、`gate`、`incident`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`monitoring_drill.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本，逐项观察 `fail` / `ok_with_skip` / `skip` 都以退出码 1 收口；不改公共夹具源。**副本与子命令对应**：

   | 副本文件 | 给哪个子命令 | 预置缺陷 | 预期 |
   |---|---|---|---|
   | `fixture_logs_broken.jsonl` | `trace` | 缺 `span_name`、孤立 Span、非法时间戳、时钟倒退、非法状态 | `fail`，退出码 1 |
   | `fixture_metrics_gappy.csv` | `metrics` | 第 1 个窗口没有任何样本 | `fail`（`window_gaps`），退出码 1 |
   | `fixture_slo_alert_rules.json`、`fixture_alert_observations.json` | `alerts` | 不改动时仍为一条 firing、一条静默去重、一条观测不足 `skip`；供手工改阈值/窗口/持续条件 | 默认 `fail`（firing），退出码 1 |
   | `fixture_drift_current_shift.csv` | `drift` | 金额桶偏移、1 个缺失值、未见过类别 `marketplace` | `fail`（`review_required=true`），退出码 1 |
   | `fixture_mlops_bundle_bad.json` | `gate` | 数据卡缺字段、版本不一致、回归门 `skip`、占位值 | `fail`，退出码 1 |
   | `fixture_incident_bad.json` | `incident` | 严重级非法、时间线倒序、根因无证据、行动项缺负责人/验证 | `fail`，退出码 1 |

   改完副本用单阶段重跑：`python monitoring_drill.py --mode run --stages alerts --rules out/defects/fixture_slo_alert_rules.json --observations out/defects/fixture_alert_observations.json`（`trace`/`metrics`/`drift`/`gate`/`incident` 类推，各自传自己的 `--logs`/`--metrics`/`--baseline`+`--current`/`--bundle`/`--incident`）。
3. **练习起点**（`practice.py` + `tests/test_c05.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不引用基础册第 51 章或第 50 章读数。
- 默认驱动只覆盖公共夹具里能触发 `fail`/`ok_with_skip` 的路径；`alerts` 夹具一条规则 firing、一条静默去重、一条观测跨度不足 `skip`，默认不替换它；`drift` 未传 `--labels` 时为 `ok_with_skip`，这是本公共夹具的既定行为。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；`out/` 已在 `.gitignore` 中忽略，不提交仓库、不发布。
- L1/L2 不调用真实 APM/日志/追踪/告警平台，不联网、不要求 Docker；真实平台属 L3 地图，未实现、未验证。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c05
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。

## 2. 命令链与预期输出

在 `code/shiguang/track-c/c05` 目录执行（默认参数指向公共模块 `../../common/monitoring-mlops/fixtures/` 的测试夹具）：

```powershell
python monitoring_drill.py --mode run
python monitoring_drill.py --mode run --stages trace,metrics,gate,incident
python monitoring_drill.py --mode run --stages trace --logs out/does_not_exist.jsonl
python monitoring_drill.py --mode defects
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/monitoring-mlops/fixtures/...`（从 `c05` 出发：`track-c/c05` → `shiguang` → `common`）。`monitoring_drill.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-c/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python monitoring_drill.py --mode run`：退出码 1，`status="fail"`；`summary` 为 6 阶段；`trace`、`metrics`、`gate`、`incident` 为 `ok`；`alerts` 为 `fail`（`MX-rule-error-rate` 为 `firing`，`MX-rule-tool-timeout` 为 `skip`）；`drift` 为 `ok_with_skip`（`label_quality_status="skip"`，**退出码 1**）。
- `python monitoring_drill.py --mode run --stages trace,metrics,gate,incident`：退出码 0，`status="ok"`；`trace` 阶段 `trace_count=2`、`error_trace_count=1`、`first_error_spans` 含 `MX-s2-05`；`metrics` 阶段 `window_count=2`；`gate` 阶段 `gate_passed=true`；`incident` 阶段 `status=ok`。
- `python monitoring_drill.py --mode run --stages trace --logs out/does_not_exist.jsonl`：退出码 2，`status="error"`，该阶段 `returncode=2`。
- `python monitoring_drill.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；`trace`/`metrics`/`alerts`/`drift`/`gate`/`incident` 均按预期非 0 退出（`alerts` 副本内容同默认：一条 firing；其余为 `fail`）；总体 `status="fail"`、退出码 1。
- 退出码约定：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；2 参数/输入/公共模块缺失（`error`）。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| Trace 还原、指标聚合、SLO/告警、漂移/质量、门禁、事故复盘 | `common/monitoring-mlops/{trace_logs,metrics,alerts,drift,mlops_gate,incident_review}.py` | 只读调用 |
| 缺陷副本构造 | — | `monitoring_drill.py prepare_defects` 写 `out/defects/` |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`triage_symptom`（症状 → 首查段）、`error_budget`（SLO 观测 → 预算消耗/剩余）、`gate_blocks_release`（门禁记录 → 是否阻断）、`should_rollback_first`（现场条件 → 是否先回滚止损）。输入输出约定见 docstring；实现后 `pytest` 断言自动生效。
