# review record（公共源 compliance-risk）

- 日期：2026-12-24
- 范围：`code/shiguang/common/compliance-risk/`（`main.py`、`common.py`、`license_ledger.py`、`content_label.py`、`content_safety.py`、`risk_assess.py`、`incident_report.py`、`compliance_review.py`、`_selfcheck.py`、`fixtures/`、`tests/`、`README.md`、`RUNS.md`、`CHECKLIST.md`）与 `book/common/compliance-risk/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；不新增数据事实、ID、schema、seed 或 gold；不进入 `docs/case-shiguang.md`；规则、评分、策略、复核周期为示例参数，不是法律要求、不是合规结论、不是真实组织读数；ID 用泛化前缀 `CX`
- 内容边界：不提供法律意见或合规定论；不写具体机构/厂商结论、价格、榜单、公司名单、法规条文编号或罚款数字；不写真实个人信息或可复用攻击 Prompt
- AI 生成说明：代码、夹具与正文由 AI 代理起草；本次起草未实跑运行时项，`RUNS.md` 照实标“未运行（未验证）”；静态门检查已执行，见下表。

## 设计要点

- `common.py`：`CheckError`（退出码 2）、`load_json`/`load_contract`、`require_section`/`require_keys`、`missing_fields`/`missing_keys`、`parse_date`/`parse_utc`、`report()` 四值状态（`ok`/`ok_with_skip`/`skip`/`fail`）与 `blocking_skips`、`exit_code_for()` 仅 `status="ok"` 返回 0；`skipped()` 要求非空 `reason`；`skip` 不算通过。
- `license_ledger.py`：校验 `items` 必需字段、组件类型/许可状态/结论允许值、`allowed_uses` 与 `planned_uses` 越界、义务字段与类型、`required_obligations` 是否齐备、`non_commercial` vs `commercial_use`、`limited_use` vs `redistribution` 冲突、证据字段与日期；`unknown`/`needs_review`/`prohibited` 或非 `allow` 结论均 `fail`；空台账 `skip`。
- `content_label.py`：`label_policy` 由夹具显式给出（缺策略或缺字段退出 2）；人工内容不适用时记 `not_applicable`，无 AI 内容整项 `skip`；AI 内容校验来源/内容类型/结论、可见标识、元数据字段与一致性、披露、生成记录字段与 `content_ref`/`owner` 一致性。
- `content_safety.py`：教学 taxonomy 校验（必需字段、严重度、布尔复核开关）；案例校验类别是否存在、严重度、决策、`requires_human_review` 或 `human_review_severities` 必须人工复核、`human_reviewed` 须有 `reviewer`、注入疑似类别不得 `allow`、拦截/转人工须有原因、须有证据引用；`summary` 仅夹具计数。
- `risk_assess.py`：`scoring` 缺失/字段不全/范围或公式非法/分值越界 → 退出 2；校验评分与 `likelihood*impact` 一致、高风险缺缓解/owner/验证、残余风险高于原风险、高风险缺复核日期、`review_required` 且残余高时缺复核日期、`legal_review` 状态与 `pending_legal_review` 到期日；待法务项记 `skip`（`ok_with_skip`）。评分阈值不内置，不宣称通用风险方法论。
- `incident_report.py`：必需字段（缺失字段与空值区分）、事件类型/严重级允许值、发现时间、受影响方、证据引用（唯一 id、允许字段）、时间线升序与引用已登记证据、控制/止损、根因（有证据引用）、报告决策（`reported`/`not_required` 须有审批记录，`pending_legal_review` 须有 owner/due 并记 `skip`）、责任人、纠正措施（负责人/截止/验证，截止不早于发现日期）、可选 `lessons`/`drill`（缺失记 `skip`；提供时校验场景、缺口、责任人与验证）；`completeness` 按通过/失败项计算。
- `compliance_review.py`：缺失台账字段、复核人/责任人、复核日期；条目校验合规域、状态、证据引用与版本指针一致、复核日期与下次到期（逾期记 `overdue` 并 `fail`）、例外审批与到期日（已过期 `fail`）、`blocked`/`needs_action` 整改 owner/due、`pending_legal_review` owner/due（记 `skip`）、`not_reviewed` 记 `skip`、可选 `third_party_audit` 缺失记 `skip` 并校验字段；空台账 `skip`。
- `main.py`：6 个子命令 `license`/`label`/`safety`/`risk`/`incident`/`review`；`--contract` 默认 `fixtures/contract.json`；输入夹具必须显式给出；支持 `--out`；`CheckError`/`ValueError` 统一退出 2。

## 正文静态门（已 grep 核对）

| 项 | 状态 | 说明 |
|---|---|---|
| 无 YAML、无 H1 | 通过 | 文件以 `## ` 开头；`^# ` 仅出现在 PowerShell 代码块注释内（去代码块后 0 命中） |
| 无“真实一天”、无方向名、无方向内 ID、无内部案例编号 | 通过 | grep 0 命中 |
| 裸章号 | 通过 | 仅“基础册第 N 章”，无其他“第 N 章” |
| 手写图表号 | 通过 | `[图表] N.M` 0 命中，全部 `@fig-`/`@tbl-` |
| 首个 H2 | 通过 | `## 合规与风险：从许可清单到持续复核` |
| H2 数量与顺序 | 通过 | 10 个 H2：证据链→许可链→标识披露→内容安全与风险→事故报告→合规运营→共享代码→常见失败→下一章接口→L3 地图 |
| 每节 `> **本节目标（L…）**` | 通过 | 10 节均有 |
| 图表自动编号 | 通过 | 2 个 `#fig-comp-*`（Mermaid `flowchart LR`）+ 10 个 `#tbl-comp-*`，引用与标签一一对应 |
| 去代码块 CJK | 通过 | 6,298（不含 3 个围栏块；按 `[\u4e00-\u9fff]` 计数，区间 5,800–6,300） |

## 工程门

| 项 | 状态 | 说明 |
|---|---|---|
| `python -m pytest -q` | 未运行 | 本次未实跑 |
| `python -m ruff check .` | 未运行 | 本次未实跑 |
| `python -m ruff format --check .` | 未运行 | 本次未实跑 |
| `python -m compileall -q .` | 未运行 | 本次未实跑 |
| `main.py` 六个子命令 | 未运行 | 本次未实跑 |
| `python --version` | 3.12.10 | 本机 |

## 未验证项

- 本机 `pytest`、`ruff check`、`ruff format --check`、`compileall`、`main.py` 六个子命令均未执行，未预填通过结论。
- 真实法务意见、监管备案/报告、内容审核服务、治理审计/认证与第三方评估属 L3 地图范围，未实现、未验证。
- macOS/Linux 实机、远端 CI、`quarto render` 与 Mermaid 视觉验证未验证。
