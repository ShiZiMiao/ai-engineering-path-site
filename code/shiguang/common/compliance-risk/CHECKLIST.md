# compliance-risk 公共源自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。规则、评分、策略、复核周期为示例参数，不是法律要求、不是合规结论、不是真实组织读数。**运行时项当前未运行，不预填通过结论；复跑后按实际输出记录。**

- [ ] `python -m pytest -q` 退出码 0（`tests/test_compliance_risk.py`）
- [ ] `python -m ruff check .` 输出 `All checks passed!`
- [ ] `python -m ruff format --check .` 无待格式化文件
- [ ] `python -m compileall -q .` 退出码 0
- [ ] `python main.py license --ledger fixtures/fixture_license_ok.json` 退出码 0，`status=ok`
- [ ] `python main.py license --ledger fixtures/fixture_license_bad.json` 退出码 1，`failed` 含 `item:CX-data-101`、`item:CX-content-102`、`item:CX-code-103`、`item:CX-model-104`、`item:CX-gen-105`
- [ ] `python main.py label --ledger fixtures/fixture_label_ok.json` 退出码 0，`status=ok`（人工内容为 `not_applicable`）
- [ ] `python main.py label --ledger fixtures/fixture_label_bad.json` 退出码 1，`failed` 含四个条目，缺陷为缺可见标识、元数据缺字段、未披露、生成记录缺字段
- [ ] `python main.py safety --cases fixtures/fixture_content_safety_ok.json --taxonomy fixtures/fixture_content_taxonomy.json` 退出码 0，`status=ok`
- [ ] `python main.py safety --cases fixtures/fixture_content_safety_bad.json --taxonomy fixtures/fixture_content_taxonomy.json` 退出码 1，`failed` 含未复核高风险、注入疑似自动放行、未知类别、缺原因与证据
- [ ] `python main.py risk --assessment fixtures/fixture_risk_ok.json` 退出码 0，`status=ok`，`high_risks` 含 `CX-risk-001`、`CX-risk-003`
- [ ] `python main.py risk --assessment fixtures/fixture_risk_bad.json` 退出码 1，`status=fail`，缺陷含评分与公式不符、高风险无缓解/无 owner、残余风险高于原风险、缺复核日期与验证、待法务项无到期日
- [ ] `python main.py incident --report fixtures/fixture_incident_ok.json` 退出码 0，`status=ok`，`reporting_decision=not_required`
- [ ] `python main.py incident --report fixtures/fixture_incident_bad.json` 退出码 1，`status=fail`，缺陷含事件类型非法、缺受影响方、时间线倒挂、引用未登记证据、根因无证据、报告决策缺原因/期限/证据、纠正措施缺负责人/验证
- [ ] `python main.py review --ledger fixtures/fixture_review_ok.json` 退出码 1，`status=ok_with_skip`（`not_reviewed` 与 `pending_legal_review` 为 skip）
- [ ] `python main.py review --ledger fixtures/fixture_review_bad.json` 退出码 1，`status=fail`，缺陷含缺复核人与责任人、版本指针不一致、复核逾期、阻断项无整改、例外缺审批与到期日、待法务项缺 owner/due
- [ ] 缺文件 / 缺契约段 / 缺必需参数 / 非法 JSON / 缺 `label_policy` 或 `scoring` → 退出码 2，stderr 含 `error:`
- [ ] `fixtures/` 所有 JSON 夹具含 `_notice`“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；`_example_notice` 或相应声明含“示例参数”
- [ ] 模块文件名不与标准库同名（无 `select.py`/`trace.py`/`logging.py`/`license.py` 等）
- [ ] 核心代码仅标准库；`pytest`/`ruff` 为开发依赖；无网络、无 GPU、无 API key、无 Docker、无大文件、无跨模块 import
- [ ] `book/common/compliance-risk/body.qmd` 静态门：无 YAML、无 H1、无“真实一天”、无方向名、无方向内 ID、无裸章号（仅“基础册第 N 章”）、无手写图表号、无内部案例编号；首个 H2 与任务书一致；图表全部 `@fig-`/`@tbl-`
- [ ] `body.qmd` 去代码块 CJK 在 5,800–6,300 区间（以 `scripts/count_cjk.py` 实跑为准）
