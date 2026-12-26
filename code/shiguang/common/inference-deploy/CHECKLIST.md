# inference-deploy 公共源自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。`fixture_cost_params.json` 与 `fixture_capacity_scenario.json` 为示例参数，不是报价、不是实测。**本会话命令执行被环境权限拦截，以下实跑项由调度方在 `code/shiguang/common/inference-deploy/` 实跑后勾选；未实跑前一律保持未勾选。**

- [ ] `python -m pytest -q` 退出码 0（39 条用例全通过）
- [ ] `python -m ruff check .` 输出 `All checks passed!`
- [ ] `python -m ruff format --check .` 无待格式化文件
- [ ] `python -m compileall -q .` 退出码 0
- [ ] `python main.py baseline --input fixtures/fixture_baseline_ok.csv` 退出码 0，`status=ok`
- [ ] `python main.py baseline --input fixtures/fixture_baseline_tail.csv` 退出码 1，`status=fail`，`timeout_rate` 在 `failed`，P95 显著高于 P50
- [ ] `python main.py baseline --input fixtures/fixture_baseline_bad.csv` 退出码 1，`failed` 含 `required_fields`、`allowed_status`，后续项 `skip`
- [ ] `python main.py cost --params fixtures/fixture_cost_params.json` 退出码 0，`cost_per_unit`≈8.333333，`sensitivity` 4 项，带“示例参数”声明
- [ ] `python main.py cost` 缺参数/利用率 ≤ 0 → 退出码 2；缺 `sensitivity` → `sensitivity` 为 skip、`ok_with_skip`、退出 1
- [ ] `python main.py capacity --scenario fixtures/fixture_capacity_scenario.json` 退出码 0，`required_instances=2`、`p95_required_instances=3`
- [ ] `python main.py capacity` 余量 ≤ 0 → 退出码 2；`p95_output_tokens < avg_output_tokens` → fail；缺 `avg_latency_s` → `concurrency` 为 skip、退出 1
- [ ] `python main.py config --config fixtures/fixture_config_ok.json` 退出码 0，`status=ok`
- [ ] `python main.py config --config fixtures/fixture_config_bad.json` 退出码 1，`failed` 含 `max_output_within_context`、`max_concurrency`、`timeouts`、`retry_budget_vs_timeout`、`readiness_timeout_vs_load`、`endpoints`、`log_fields`、`secret_refs`、`plaintext_secret_scan`
- [ ] `python main.py config` 删掉 `metric_fields` → `metric_fields` 为 skip、`ok_with_skip`、退出 1；健康与就绪端点相同 → `endpoints` fail
- [ ] `python main.py degrade --thresholds fixtures/fixture_degrade_thresholds.json` 退出码 0，四级全触发，`quality_gate=required`
- [ ] `python main.py degrade` 缺阈值/缺阶梯步骤/阶梯顺序不符 → 退出码 2；缺 `observation` → `observation` skip、`ok_with_skip`、退出 1；量化版本未标质量门 → `quality_gate` fail
- [ ] `python main.py select --scenarios fixtures/fixture_select_scenarios.json` 退出码 0，三个场景分别给出 `online_serving`/`fp16`、`offline_batch`/`fp8`/`quality_gate=required`、`managed_api`/`not_applicable`
- [ ] `python main.py select` 场景字段不全或允许形态均不满足 → 该场景 skip；`allowed_forms` 为空 → 退出码 2
- [ ] 缺输入文件 / 非法 JSON / 契约缺段 → 退出码 2，stderr 含 `error:`
- [ ] `fixtures/` 所有 `fixture_*` 与 `contract.json` 含 `_notice`“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；成本/容量夹具另含 `_example_notice`“示例参数，不是报价、不是实测”
- [ ] 无密钥（`fixture_config_bad.json` 中的 `sk-...` 为故意构造的缺陷样例，不是真实密钥）、无网络请求、无 GPU/引擎/云调用、无大文件、无跨模块 import
- [ ] `book/common/inference-deploy/body.qmd` 静态门：无 YAML/H1/真实一天/方向名/方向内 ID/裸章号/手写图号/内部案例编号；首个 H2 与任务书一致；图表全部 `@fig-`/`@tbl-`
- [ ] `body.qmd` 去代码块 CJK 在 5,800–6,300 区间（实测 6,190）
