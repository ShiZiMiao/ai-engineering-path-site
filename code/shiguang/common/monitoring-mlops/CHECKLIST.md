# monitoring-mlops 公共源自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不作为案例数据引用。SLO/阈值/窗口/分桶为示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数。**第 1 轮修改后运行时项待调度方复跑（复跑前不预填通过结论）；2026-12-24 调度方首轮实跑结果见 `RUNS.md`（40 passed）。**

- [ ] `python -m pytest -q` 退出码 0（`tests/test_monitoring_mlops.py` 共 40 条 `def test_`）
- [ ] `python -m ruff check .` 输出 `All checks passed!`
- [ ] `python -m ruff format --check .` 无待格式化文件
- [ ] `python -m compileall -q .` 退出码 0
- [ ] `python main.py trace --logs fixtures/fixture_logs_ok.jsonl` 退出码 0，`status=ok`，两条 trace（一条 ok、一条 error，首个错误 Span 指向超时的工具 Span）
- [ ] `python main.py trace --logs fixtures/fixture_logs_broken.jsonl` 退出码 1，`failed` 含 `required_fields`、`allowed_values`、`durations`、`parent_links` 等，`reconstruct` 为 `skip`
- [ ] `python main.py metrics --input fixtures/fixture_metrics.csv` 退出码 0，`window_count=2`，含 `derived` 成功率/错误率/超时率与 `percentiles`
- [ ] `python main.py metrics --input fixtures/fixture_metrics_gappy.csv` 退出码 1，`failed` 含 `window_gaps`，`gaps` 非空且带原因
- [ ] `python main.py alerts --rules fixtures/fixture_slo_alert_rules.json --observations fixtures/fixture_alert_observations.json` 退出码 1（存在 firing 规则），`slos` 含 `error_budget_consumed`/`error_budget_remaining`，`deduplicated` 非空，一条规则因观测跨度不足 `skip` 写原因
- [ ] `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv` 退出码 1（`ok_with_skip`），`label_quality` 为 `skip` 且带原因
- [ ] `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_shift.csv` 退出码 1，`review_required=true`，`features` 含 `psi`/`null_rate_delta`/`unseen_category_rate`
- [ ] `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_small_sample.csv` 退出码 1（`ok_with_skip`），各特征 `skip`，`min_samples` 检查带原因
- [ ] `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv --labels fixtures/fixture_quality_labels_delayed.json` 退出码 1，`label_quality.status=skip`，覆盖率 0.7 低于 0.8
- [ ] `python main.py gate --bundle fixtures/fixture_mlops_bundle_ok.json` 退出码 0，`gate_passed=true`
- [ ] `python main.py gate --bundle fixtures/fixture_mlops_bundle_bad.json` 退出码 1，`failed` 含 `section:data_card`、`status:regression_gate`、`version_consistency`、`version_linkage:command`、`version_linkage:code_commit`、`repro_manifest_linkage`，`optional:notes` 为 `skip`
- [ ] `python main.py incident --incident fixtures/fixture_incident_ok.json` 退出码 0，`completeness=1.0`
- [ ] `python main.py incident --incident fixtures/fixture_incident_bad.json` 退出码 1，`failed` 含 `severity`、`timeline`、`root_cause`、`mitigation`、`action_items`，`lessons` 为 `skip`
- [ ] 缺文件 / 缺契约段 / 缺必需参数 / 非法 JSON → 退出码 2，stderr 含 `error:`
- [ ] `fixtures/` 所有 JSON 夹具含 `_notice`“测试夹具，不是数据集；不用于业务读数/不作为案例数据引用”；CSV/JSONL 文件头或 `_example_notice` 含“示例参数”声明
- [ ] 模块文件名不与标准库同名（`trace_logs.py`、`mlops_gate.py`、`incident_review.py` 等，无 `select.py`/`trace.py`/`logging.py`）
- [ ] 核心代码仅标准库；`pytest`/`ruff` 为开发依赖；无网络、无 GPU、无 API key、无 Docker、无大文件、无跨模块 import
- [ ] `book/common/monitoring-mlops/body.qmd` 静态门：无 YAML、无 H1、无“真实一天”、无方向名、无方向内 ID、无裸章号（仅“基础册第 47 章”）、无手写图表号、无内部案例编号；首个 H2 与任务书一致；图表全部 `@fig-`/`@tbl-`
- [ ] `body.qmd` 去代码块 CJK 在 5,800–6,300 区间（grep 口径粗计约 6,284，以 `scripts/count_cjk.py` 实跑为准）
