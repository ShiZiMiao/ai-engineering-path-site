# B13 监控与 MLOps：编排演练、缺陷副本、B 侧 model-review 与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/monitoring-mlops/fixtures/` 的日志、指标、告警规则、漂移表、门禁包与事故记录夹具都是**测试夹具，不是数据集；不用于正文读数、不作为案例数据引用**；SLO、阈值、窗口、分桶是**示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数**。本目录不联网、不调用 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key。

本目录是方向 B 第 13 章（B13）《监控与 MLOps》的 B 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/monitoring-mlops/`；本目录只做四件 B 侧的事：

1. **编排演练**（`mlops_review.py --mode run`）：只读调用公共模块六个子命令（`trace`、`metrics`、`alerts`、`drift`、`gate`、`incident`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`mlops_review.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本，逐项观察 `fail` / `ok_with_skip` / `skip` 都以退出码 1 收口；不改公共夹具源；
3. **B 侧主线演练**（`mlops_review.py --mode model-review`）：把漂移、门禁与事故夹具复制到 `out/model_review/`，按 `drift`（正常/漂移/小样本/延迟标签）→ `gate`（正常/缺陷）→ `incident`（正常/缺陷）运行 8 个检查，写出 `out/model_review/summary.json`，只按公共 `status` 给出建议动作（`review_required` 触发复核、`gate` 非 `ok` 阻断、`ok_with_skip` 补样本/标签或写明原因）；`--keep-model-review` 只在 `--mode model-review` 下生效，复用已有副本、不重写手工改动；
4. **练习起点**（`practice.py` + `tests/test_b13.py`）：4 个 B 侧 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `b13/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- 公共正文里的“数据管道章”在本册指 B1《数据管道与标注》，“上线部署章”指 B11，“上一章”指 B12。
- L1/L2 不调用真实 APM/日志/追踪/告警/MLOps 平台，不联网、不要求 Docker；真实平台属 L3 地图，未实现、未验证。

## 1. 安装（Windows PowerShell）

从仓库根开始，**先 `cd` 进本章目录再建 venv、装依赖**（`requirements.txt` 在本目录；不要在仓库根装）：

```powershell
cd code/shiguang/track-b/b13          # 先进入本章目录
py -3.12 -m venv .venv                # 在 b13 目录内建虚拟环境
.\.venv\Scripts\Activate.ps1          # 激活
python -m pip install -r requirements.txt   # 再装开发依赖
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-b/b13` 目录执行（默认参数指向公共模块 `../../common/monitoring-mlops/fixtures/` 的测试夹具）：

```powershell
python mlops_review.py --mode run
python mlops_review.py --mode defects
python mlops_review.py --mode model-review
python mlops_review.py --mode model-review --keep-model-review
python mlops_review.py --mode run --stages drift --baseline out/model_review/fixture_drift_baseline.csv --current out/model_review/fixture_drift_current_ok.csv --labels out/model_review/fixture_quality_labels_delayed.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/monitoring-mlops/fixtures/...`（从 `b13` 出发：`track-b/b13` → `shiguang` → `common`）。`mlops_review.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共脚本；不要写成 `../common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python mlops_review.py --mode run`：退出码 1，`status="fail"`；`summary` 为 6 阶段；`trace`、`metrics`、`gate`、`incident` 为 `ok`；`alerts` 为 `fail`（`MX-rule-error-rate` 为 `firing`，`MX-rule-tool-timeout` 为 `skip`；重复规则同时静默，通知为 `suppressed_by_silence`）；`drift` 为 `ok_with_skip`（`label_quality_status="skip"`，**退出码 1**）。**退出码 1 是“有检查未通过”的预期信号，不是命令跑坏**；只有参数、输入或契约错误才是退出 2。
- `python mlops_review.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；`trace`、`metrics`、`alerts`、`drift`、`gate`、`incident` 均按预期非 0 退出；总体 `status="fail"`、退出码 1。
- `python mlops_review.py --mode model-review`：副本写入 `out/model_review/` 并写 `summary.json`；`drift_ok`、`drift_small`、`drift_delayed` 为 `ok_with_skip`，`drift_shift` 为 `fail`（`review_required=true`），`gate_ok`、`incident_ok` 为 `ok`，`gate_bad`、`incident_bad` 为 `fail`；总体 `status="fail"`、退出码 1。`drift_small` 顶层是 `ok_with_skip`、退出 1，不是 `skip`。
- `--mode model-review --keep-model-review`：不重写 `out/model_review/`，直接复用已有副本（包含手工改动）；副本缺失时退出码 2 并提示先跑一次 `--mode model-review`。
- `--mode run --stages drift ...`：按传入副本单阶段重跑；改完副本后不要重跑 `--mode model-review`（会覆盖改动），用单阶段重跑或 `--keep-model-review`。
- `--mode run --keep-model-review`：按参数错误处理，stderr 输出 `input_error:`，退出码 2。
- 退出码两层口径：公共 `main.py` 正常/失败输出 JSON `status`（`ok`/`ok_with_skip`/`skip`/`fail`）并返回 0/1；参数、输入、契约错误走 stderr `error:` + 退出 2（**没有** JSON `status="error"`）。`mlops_review.py` 汇总 JSON：`status` 为 `ok`（退出 0）、`ok_with_skip`/`skip`/`fail`（退出 1）、`error`（参数/输入/公共模块缺失，退出 2）。
- `pytest`：编排六阶段、缺陷副本不改公共源、缺失输入退出 2、相对路径按调用者 cwd 解析、`model-review` 结果与建议动作、`--keep-model-review` 语义、练习断言（未实现时自动 skip）。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| Trace 还原、指标聚合、SLO/告警、漂移/质量、门禁、事故复盘 | `common/monitoring-mlops/{trace_logs,metrics,alerts,drift,mlops_gate,incident_review}.py` | 只读调用 |
| 缺陷副本与 model-review 副本构造 | — | `mlops_review.py prepare_defects` / `prepare_model_review` 写 `out/` |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`triage_b_symptom`（B 侧症状 → 首查方向）、`drift_review_action`（特征报告 + 标签质量 → 建议动作）、`version_pointers_consistent`（门禁夹具版本指针是否齐全一致）、`panel_gaps`（漂移与质量监控面板缺项）。输入输出约定见 docstring；实现后 `pytest` 断言自动生效。

## 5. 边界与未验证项

- 不重讲基础册第 13/47/50/58/62 章同层；不展开 B2 评测方法、B8 的 PSI 推导与分箱、B10 的指标树/看板设计、B11 的镜像/代理/日志落盘、B12 的基线与降级、B14 合规、C12 引擎内部。
- 不把静态校验或夹具回放说成真实平台监控、模型评测或线上读数；L3 真实 APM/日志/追踪/告警/托管 MLOps 只给地图并标“未验证”。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实平台。`RUNS.md` 与 `review-record.md` 在写作环境中未执行命令，全部标“未跑/未验证”；调度方复跑后回填。
- 写作时主流做法：结构化日志加 Trace ID/Span 串调用链、指标与 SLO 驱动告警、分布与质量代理指标看漂移、数据卡/模型卡/复现清单串起门禁与回滚闭环；工具 2–3 年一变，请查最新官方文档：OpenTelemetry <https://opentelemetry.io/>；Prometheus <https://prometheus.io/>；Grafana <https://grafana.com/>；MLflow <https://mlflow.org/>。
