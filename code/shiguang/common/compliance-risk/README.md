# 公共 compliance-risk 最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_*` 与 `contract.json` 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。`fixture_label_*.json`、`fixture_content_taxonomy.json`、`fixture_content_safety_*.json`、`fixture_risk_*.json`、`fixture_incident_*.json`、`fixture_review_*.json` 与 `contract.json` 另标**示例参数，不是法律要求、不是合规结论、不是真实组织读数**。文件头 `_notice`/`_example_notice` 与 README 同步标注；夹具使用泛化前缀 `CX`，不使用 `SP`/`O`/`KB`/`E`/`EV`/`PV`/`IP` 等已登记前缀。

本目录是方向册公共章《合规与风险》的最小共享代码：许可与授权链台账校验、生成合成内容标识与披露检查、内容安全分类清单与人工复核检查、风险评估评分与残余风险、合规事件与报告决策/纠正措施/演练复盘、合规运营复核台账。Python 3.12；核心只用标准库，开发依赖 `pytest`、`ruff`；CPU-only、离线、无 API key；**不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不启动真实服务、不访问云服务**；输入只读，不改源夹具。

> 本目录只做工程记录与离线校验，**不提供法律意见、不提供合规结论、不是内容审核服务、不是模型评测**。“合规是底线，不是许可证”；“待法务确认”是显式 `skip`，不是通过；跳过不算通过。

## 1. 目录

```text
code/shiguang/common/compliance-risk/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py               # CLI: license / label / safety / risk / incident / review
├── common.py             # 错误类型、JSON 读取、契约校验、日期/ID 校验、报告格式
├── license_ledger.py     # 许可与授权链台账检查（来源、许可状态、用途、义务、证据）
├── content_label.py      # 生成合成内容标识/披露检查（可见标识、元数据、披露、记录、策略）
├── content_safety.py     # 内容安全分类清单与注入疑似/人工复核检查
├── risk_assess.py        # 风险评估评分、缓解/责任人/残余风险/复核日期检查
├── incident_report.py    # 合规事件记录、报告决策、证据保全、纠正措施与演练复盘检查
├── compliance_review.py  # 合规运营台账：责任人、复核周期、逾期、例外、版本关联、第三人检查
├── fixtures/             # 测试夹具（不是数据集）
├── tests/                # pytest 软件测试
├── _selfcheck.py         # 可选：不依赖 pytest/ruff 的标准库自检脚本
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

模块命名避开标准库同名：不使用 `select.py`、`trace.py`、`logging.py`、`json.py`、`csv.py`、`queue.py`、`statistics.py`、`license.py` 等；测试会列出目录模块并断言不与标准库模块名冲突。

## 2. 安装与运行（Windows PowerShell 与 bash）

在仓库根执行。PowerShell：

```powershell
cd code/shiguang/common/compliance-risk
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/common/compliance-risk
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。以下命令都在 `code/shiguang/common/compliance-risk/` 下执行，路径按 cwd 写清。

## 3. 命令链与预期输出字段

`--contract` 默认指向 `fixtures/contract.json`；**输入夹具与所需配置（`--taxonomy`、`label_policy`、`scoring`）必须显式给出**（不提供默认场景，不内置许可允许结论、风险阈值、复核天数、法域规则或示例策略）：

```powershell
python main.py license --ledger fixtures/fixture_license_ok.json --contract fixtures/contract.json --out reports/license.json
python main.py license --ledger fixtures/fixture_license_bad.json
python main.py label --ledger fixtures/fixture_label_ok.json --contract fixtures/contract.json --out reports/label.json
python main.py label --ledger fixtures/fixture_label_bad.json
python main.py safety --cases fixtures/fixture_content_safety_ok.json --taxonomy fixtures/fixture_content_taxonomy.json --contract fixtures/contract.json --out reports/safety.json
python main.py safety --cases fixtures/fixture_content_safety_bad.json --taxonomy fixtures/fixture_content_taxonomy.json
python main.py risk --assessment fixtures/fixture_risk_ok.json --contract fixtures/contract.json --out reports/risk.json
python main.py risk --assessment fixtures/fixture_risk_bad.json
python main.py incident --report fixtures/fixture_incident_ok.json --contract fixtures/contract.json --out reports/incident.json
python main.py incident --report fixtures/fixture_incident_bad.json
python main.py review --ledger fixtures/fixture_review_ok.json --contract fixtures/contract.json --out reports/review.json
python main.py review --ledger fixtures/fixture_review_bad.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

每个子命令都支持 `--contract <path>` 与 `--out <path>`（把结果 JSON 写到该路径，同时打印到标准输出）。

| 命令 | 读什么 | 关键输出字段 | 退出码语义 |
|---|---|---|---|
| `license --ledger <json>` | 许可与授权链台账（`items`：`component_id`、`component_type`、`source`、`license_status`、`allowed_uses`、`obligations`、`evidence_ref`、`decision`；可选 `planned_uses`、`required_obligations`） | `items`（含 `findings`、`status`）、`checks`、`failed`、`skipped` | 正常 0；许可不明/缺来源或证据/用途越界/义务冲突/未放行 1；空台账 `skip` 1；缺文件/契约 2 |
| `label --ledger <json>` | 标识/披露记录与显式 `label_policy`（`requires_visible`/`requires_metadata`/`requires_disclosure`/`requires_record`） | `items`（`status`：`pass`/`fail`/`not_applicable`）、`not_applicable`、`label_policy`、`checks`、`failed`、`skipped` | 正常 0；缺可见标识/元数据/披露/记录、字段不一致、人工内容结论错 1；无 AI 内容 `skip` 1；缺策略/契约 2 |
| `safety --cases <json> --taxonomy <json>` | 教学类别（不是平台违禁清单）与内容安全案例清单（含 `escalation_rules`） | `cases`（`findings`、`status`）、`summary`（仅夹具计数）、`checks`、`failed`、`skipped`、`taxonomy_source` | 正常 0；未知类别/高风险未复核/注入疑似自动放行/缺原因或证据 1；空案例集 `skip` 1；缺 taxonomy/契约 2 |
| `risk --assessment <json>` | 风险评估与显式 `scoring`（`scale_min`/`scale_max`/`score_formula`/`high_threshold`/`residual_high_threshold`/`review_required`） | `items`（`score`、`level`、`residual_score`、`residual_level`、`findings`）、`high_risks`、`legal_review_skips`、`scoring`、`checks` | 全过 0；评分不符/高风险缺缓解或 owner 或验证/残余高于原风险/缺复核日期/待法务项无到期日 1；待法务 `ok_with_skip` 1；空清单 `skip` 1；缺评分配置或非法分值 2 |
| `incident --report <json>` | 合规事件记录（`incident_id`、`incident_type`、`severity`、`detected_at`、`affected_parties`、`evidence_refs`、`timeline`、`containment`、`root_cause`、`reporting_decision`、`owner`、`corrective_actions`，可选 `lessons`/`drill`） | `incident_id`、`reporting_decision`、`completeness`、`checks`、`failed`、`skipped` | 完整 0；缺必需字段/时间线倒挂/缺证据/根因无证据/报告决策缺原因或期限/纠正措施缺负责人或验证 1；待法务 `ok_with_skip` 1；可选 `lessons`/`drill` 缺失 `skip`；缺文件/契约 2 |
| `review --ledger <json>` | 合规运营复核台账（`cycle_id`、`reviewer`、`review_date`、`owner`、`items`；可选 `third_party_audit`） | `cycle_id`、`items`（`findings`、`status`）、`overdue`、`blocked`、`completeness`、`checks` | 全过 0；逾期/缺责任人/复核人或证据/阻断项无整改/例外无到期日或审批/待法务无 owner 或 due/版本不一致 1；`not_reviewed`/待法务/缺第三人 `skip` 1；空台账 `skip` 1；缺契约 2 |

退出码：`0` 仅当 `status="ok"`（全部检查通过）；`1` 任一检查 `fail`，或 `status` 为 `ok_with_skip`/`skip`（**跳过不算通过**）；`2` 参数、输入文件或契约错误（文件不存在、JSON 非法、契约缺段/缺字段、`label_policy` 或 `scoring` 缺失或非法等）。`skip` 必须带 `reason`；`ok_with_skip` 与 `skip` 的退出码同样为 1。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。每个结果都带 `note: 测试夹具，不是数据集；不用于业务读数/不进入案例圣经`。README 不预填读数；实际输出以本机运行为准。

## 4. 契约 `contract.json`

契约只做字段、允许值与规则结构，不提供默认许可结论、风险阈值、复核天数、法域规则或示例策略；各段缺失、缺字段或规则无效时直接报错退出 2：

| 段 | 作用 |
|---|---|
| `license` | `required_fields`、`allowed_component_types`、`allowed_license_status`、`allowed_decisions`、`required_obligation_fields`、`allowed_obligation_types`、`evidence_required`、`evidence_fields` |
| `label` | `required_fields`、`allowed_source_types`、`allowed_content_types`、`allowed_decisions`、`label_policy_fields`（由夹具显式给值）、`metadata_required_keys`、`record_fields` |
| `safety` | `required_taxonomy_fields`、`allowed_severities`、`required_case_fields`、`allowed_decisions`、`escalation_rule_fields` |
| `risk` | `required_assessment_fields`、`required_scoring_fields`、`required_item_fields`、`mitigation_fields`、`legal_review_status` |
| `incident` | `required_fields`、`allowed_incident_types`、`allowed_severities`、`allowed_reporting_decisions`、`evidence_fields`、`timeline_fields`、`containment_fields`、`reporting_fields`、`corrective_action_fields`、`optional_fields` |
| `review` | `required_fields`、`required_item_fields`、`allowed_item_status`、`allowed_compliance_areas`、`exception_fields`、`optional_sections` |

契约不内置默认许可允许结论、评分范围、阈值、复核天数或法域规则；`label_policy`、`scoring`、`escalation_rules` 必须来自夹具/调用方。

## 5. 夹具与缺陷注入

| 夹具 | 用途 |
|---|---|
| `fixture_license_ok.json` | 正常许可与授权链：数据、代码、模型、生成内容四类，来源、许可状态、允许用途、义务与证据齐全，结论 `allow` |
| `fixture_license_bad.json` | 缺陷：许可不明仍允许、非商用/有限使用与商用/再分发冲突、缺 `share_alike` 义务、证据为空、`needs_review` 且结论未放行 |
| `fixture_label_ok.json` | 正常标识/披露记录（含 `label_policy` 示例参数）：AI 生成文本、AI 辅助图片、人工内容 `not_applicable` |
| `fixture_label_bad.json` | 缺陷：缺可见标识、元数据缺字段且未披露、生成记录缺字段（缺责任人/时间/版本）、元数据/记录不完整 |
| `fixture_content_taxonomy.json` | 教学类别定义（6 类，不是平台违禁清单） |
| `fixture_content_safety_ok.json` | 正常分类清单：拦截人工复核、注入疑似转人工、PII 复核后允许、标识缺失转人工 |
| `fixture_content_safety_bad.json` | 缺陷：高风险未人工复核、注入疑似自动放行且缺原因证据、未知类别、拦截缺原因与证据 |
| `fixture_risk_ok.json` | 正常风险清单（含显式 `scoring`、缓解、责任人、残余风险、复核日期与 `legal_review`） |
| `fixture_risk_bad.json` | 缺陷：评分与公式不符且高风险无缓解/无 owner、残余风险高于原风险、高风险缺复核日期与验证、待法务项无到期日 |
| `fixture_incident_ok.json` | 正常合规事故记录与演练复盘：时间线升序引用证据、报告决策 `not_required` 含原因/审批/期限、纠正措施含负责人/验证、含 `lessons` 与 `drill` |
| `fixture_incident_bad.json` | 缺陷：事件类型非法、缺受影响方、时间线倒挂且引用未登记证据、根因无证据、控制结果为空、报告决策缺原因/期限/证据、纠正措施缺负责人/验证 |
| `fixture_review_ok.json` | 正常复核台账：`pass`、`needs_action` 带整改、`pending_legal_review` 带 owner/due、`not_reviewed` 记 `skip`、含 `third_party_audit` |
| `fixture_review_bad.json` | 缺陷：缺复核人与台账 owner、版本指针不一致、复核逾期、阻断项无整改、例外缺补偿控制/审批/到期日、待法务项缺 owner/due、缺 `third_party_audit` |

改夹具副本即可观察门禁从通过变失败：如把许可状态改成 `unknown`、删掉可见标识、把注入疑似决策改成 `allow`、把风险项 `owner` 删掉、把复核日期改到过去。**不要改 `fixtures/` 源文件**；册内演练请复制到自己的 `out/` 目录再改。

校验口径补充：

- `license`：许可状态为 `unknown`/`needs_review`/`prohibited` 或结论非 `allow` 都会失败；`planned_uses` 必须在 `allowed_uses` 内；`required_obligations` 中列出的义务类型必须在 `obligations` 中出现；`non_commercial` 与 `commercial_use`、`limited_use` 与 `redistribution` 冲突会失败。
- `label`：`label_policy` 由夹具显式给出；人工内容结论应为 `not_applicable`，在 `items` 中标 `not_applicable` 并在 `not_applicable` 列出，不计入通过项也不静默通过；元数据 `content_id`/`source_type` 与条目一致性、生成记录 `content_ref`/`owner` 与条目一致性均会校验。
- `safety`：要求人工复核的严重度或类别（`requires_human_review`）未 `human_reviewed` 会失败；`human_reviewed` 为真但缺 `reviewer` 会失败；注入疑似类别 `decision` 为 `allow` 会失败。
- `risk`：`scoring` 缺失或公式/范围/阈值非法直接退出 2；条目数值越出范围直接退出 2；`review_required` 为真且残余风险达到 `residual_high_threshold` 时也要求 `review_date`；`pending_legal_review` 须有 `legal_review_due` 并记 `skip`。
- `incident`：`reported` 或 `not_required` 须有审批记录 `approver`；`pending_legal_review` 须有 `owner` 与 `due` 并记 `skip`；时间线引用 `evidence_id` 必须在 `evidence_refs` 中登记。
- `review`：`exception` 字段须存在（无例外写 `null`）；`blocked`/`needs_action` 须有整改 `remediation`（`owner`、`due`）；`pending_legal_review` 须有 `owner` 与 `due`；`not_reviewed` 记 `skip`；版本指针 `asset_version` 与 `evidence_ref.version` 不一致会失败。

## 6. 数据边界、owner 与未验证项

- 本目录是公共源：册内示例（`code/shiguang/track-c/c06/` 及 A16/B14 后续目录）只读调用本包或读取本包夹具到自己的 `out/` 副本，**不改本包定义与夹具源**；需要改共享契约或新增子命令时走“公共源修改请求”。
- 不读 `docs/case-shiguang.md` 业务表；不新增数据事实、ID、schema、seed 或 gold；不引用基础册任何读数。
- `license` 只校验台账字段与证据一致性，不判断具体法律效力；`label` 只按夹具显式策略检查，不判定具体法域要求；`safety` 的类别是教学构造，不是平台违禁清单、不是内容审核服务；`risk` 的评分与阈值来自夹具，不是通用风险方法论或法律风险定论；`incident` 只校验记录字段与一致性，不核查法域时限；`review` 只校验台账完整性，不输出“合规通过证书”。
- 未验证项：本机 `pytest`/`ruff`/`compileall` 与六个子命令的实跑结果见 `RUNS.md`；macOS/Linux 实机未验证；真实法务意见、监管备案/报告、内容审核服务、治理审计/认证与第三方评估属 L3 地图范围，未实现、未验证。

写作时主流做法是把每类数据、内容、代码、模型与生成内容的来源、许可与授权条件、义务和证据登进台账，对生成合成内容按项目/法域要求做可见标识、机器可读元数据与对用户披露，用教学分类清单与人工复核处理内容风险，以显式评分做风险评估并保留缓解与复核记录，把合规事件按报告决策、证据保全和纠正措施留痕，并用持续复核台账跟踪责任人、版本与到期日；法律判断、报告备案与内容审核服务以法务、合规与官方文档为准，本文不提供法律意见或合规结论；工具与监管实践 2–3 年一变，请查最新官方文档。
