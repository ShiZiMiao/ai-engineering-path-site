# review record（公共源 monitoring-mlops）

- 日期：2026-12-24
- 范围：`code/shiguang/common/monitoring-mlops/`（`main.py`、`common.py`、`trace_logs.py`、`metrics.py`、`alerts.py`、`drift.py`、`mlops_gate.py`、`incident_review.py`、`_selfcheck.py`、`fixtures/`、`tests/`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`run_checks.sh`）与 `book/common/monitoring-mlops/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；不新增数据事实、ID、schema、seed 或 gold；不进入 `docs/case-shiguang.md`；SLO、阈值、窗口、分桶为示例参数，不是 SLO 承诺/实测/平台事故或读数；ID 用泛化前缀 `MX`
- AI 生成说明：代码、夹具与正文由 AI 代理起草；起草会话未获命令执行权限，运行时项由调度方实跑；**2026-12-24 调度方实跑结果见 `RUNS.md`（40 passed、ruff/compileall 通过）；第 1 轮修改后需复跑并回填**，未复跑项照实标“待复跑”。

## 设计要点

- `common.py`：`CheckError`（退出码 2）、`load_json`/`load_jsonl`/`load_csv_with_params`/`load_contract`/`require_section`/`require_keys`、`report()` 四值状态（`ok`/`ok_with_skip`/`skip`/`fail`）与 `blocking_skips`、`exit_code_for()` 仅 `status="ok"` 返回 0、`percentile_nearest_rank`；`skip` 必须带 `reason`，跳过不算通过。
- `trace_logs.py`：JSONL 字段与值域校验（必需/可空/可选字段、状态与级别允许值、UTC 时间戳、非负时长）；按 `trace_id` 重组 Span 树，检查唯一根、重复 `span_id`、孤立 Span、父子环、子 Span 落在父 Span 时间范围内；计算根耗时、自耗时（扣子 Span 时间并集）、关键路径耗时与未覆盖等待；汇总 `tokens`、`tool_calls`，首个错误 Span 取错误状态中自身无错误子孙且最早开始者。
- `metrics.py`：窗口/分位/起点由 CSV 头 `# params` 或 `--params` 显式给出；按服务/指标/窗口聚合 `count`/`sum`/`mean`/`min`/`max`/`percentiles`；`derived` 成功率/错误率/超时率按 `metric_roles`；缺失窗口记 `gaps` 并 `fail`。
- `alerts.py`：规则与 SLO 必需字段缺失、阈值/比较符/严重级非法、引用未知 `slo_id` → `CheckError` 退出 2；观测跨度不足 `window_s`/`for_s` → `skip` 写原因；状态机 `ok`/`pending`/`firing`/`resolved`/`skip`，含恢复条件与 `recovery_condition` 持续时长；`silenced` 规则通知抑制；同 `dedup_key` 多条活跃规则去重保留首条，其余活跃规则通知为 `suppressed_by_dedup`（抑制 Inhibition 只点名）；错误预算消耗 = 坏占比 ÷ (1 − SLO 目标)，剩余为负记耗尽并 `fail`。
- `drift.py`：特征列、`bin_rule`（numeric edges 严格升序 / categorical categories）、阈值、`min_samples`、分位、`empty_bin_epsilon` 全部来自基线头 `# params` 或 `--params`；数值特征按桶算 PSI、缺失率差、分位变化；类别特征算 PSI、缺失率差与未见过类别占比；样本不足整项 `skip`；超阈值置 `review_required=true` 并 `fail`；可选 `--labels` 校验延迟标签覆盖率，不足或未提供时 `label_quality` 为 `skip` 且不下结论。
- `mlops_gate.py`：校验 `data_card`/`model_card`/`eval_gate`/`regression_gate`/`repro_manifest` 必需段与字段、占位值、门禁状态（`fail`/`skip`/`missing` 一律阻断，只有 `pass` 通过）、版本关联字段齐全与跨段指针一致、复现清单 `command`/`result_path`/`seed`/`code_commit`/`data_version` 与版本段一致；可选 `notes` 缺失为 `skip`。
- `incident_review.py`：必需字段、严重级允许值、`detected_at`、证据引用（唯一 id、允许类型）、时间线升序且引用已登记证据、影响/根因（根因须引用已登记证据）、缓解与回滚（动作/时间/结果）、行动项（条目/负责人/截止/验证，截止不早于发现日期）；可选 `lessons` 缺失为 `skip`；`completeness` 按通过/失败项计算。
- `main.py`：6 个子命令 `trace`/`metrics`/`alerts`/`drift`/`gate`/`incident`；`--contract` 默认 `fixtures/contract.json`；输入夹具必须显式给出；支持 `--out`；`CheckError`/`ValueError` 统一退出 2。

## 正文静态门（已核对，grep 口径）

| 项 | 状态 | 说明 |
|---|---|---|
| 无 YAML、无 H1 | 通过 | 文件以 `## ` 开头，`^# ` 无命中 |
| 无“真实一天” | 通过 | grep 无命中 |
| 无方向名（方向 A/B/C） | 通过 | grep 无命中 |
| 无裸章号（仅“基础册第 47 章”） | 通过 | grep 无其他“第 N 章” |
| 无手写图表号 | 通过 | grep `[图表] N.M` 无命中 |
| 无方向内 ID（C5/C6/C12/A15/B13 等）与内部案例编号 | 通过 | grep 无命中 |
| 禁用词（显然/易得/众所周知/就业承诺） | 通过 | grep 无命中 |
| 首个 H2 | 通过 | `## 监控与 MLOps：从日志、指标与追踪到复现闭环` |
| H2 数量与顺序 | 通过 | 10 个 H2：证据链→Trace/Span→指标/SLO/告警→事故/回滚/复盘→漂移/质量→MLOps 门禁→共享代码→常见失败→下一章接口→L3 地图 |
| 图表自动编号 | 通过 | 3 个 `#fig-mon-*`（Mermaid `flowchart LR` 横向）+ 10 个 `#tbl-mon-*`；引用全部 `@fig-`/`@tbl-` |
| 每节 `> **本节目标（L…）**` | 通过 | 10 节均有 |
| 修正 | 已做 | §6 与 §7 之间补空行（原“本节即达标”段与下一个 H2 紧贴） |
| 去代码块 CJK | grep 粗计约 6,284（在 5,800–6,300 内） | 排除围栏代码块（3 个 Mermaid 块合 118 CJK、PowerShell 块 0）；`scripts/count_cjk.py` 未运行，按实跑为准 |

## 工程门

| 项 | 状态 | 说明 |
|---|---|---|
| `python -m pytest -q` | 待调度方复跑 | 首轮实跑 40 passed（见 `RUNS.md`）；第 1 轮修改新增断言后待复跑，未复跑前不预填“通过” |
| `python -m ruff check .` | 待调度方复跑 | 首轮 All checks passed；修改后待复跑 |
| `python -m ruff format --check .` | 待调度方复跑 | 首轮 14 files already formatted；修改后待复跑 |
| `python -m compileall -q .` | 待调度方复跑 | 首轮退出码 0；修改后待复跑 |
| `main.py` 六个子命令 | 待调度方复跑 | 首轮结果见 `RUNS.md`；`gate` 缺陷包新增 `repro_manifest_linkage` 失败项、`alerts` 去重通知字段变化后待复跑 |
| `python --version` | 通过 | 输出 `Python 3.12.10` |

## 未验证项

- 第 1 轮修改后的 `pytest`、`ruff check`、`ruff format --check`、`compileall` 与 `main.py` 六个子命令待调度方复跑并回填 `RUNS.md`；首轮结果（2026-12-24）见 `RUNS.md` 与 `CHECKLIST.md`。
- 真实 APM/日志平台/追踪/告警/托管 MLOps 与 GPU 监控属 L3 地图范围，未实现、未验证。
- macOS/Linux 实机、远端 CI、`quarto render` 与 Mermaid 视觉验证未验证。
