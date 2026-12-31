# C6 合规与风险：串场演练、缺陷副本演练与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/compliance-risk/fixtures/` 的许可台账、标识/披露记录、内容安全案例清单、风险评估、合规事件记录与复核台账夹具都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；规则、评分、策略与复核周期是**示例参数，不是法律要求、不是合规结论、不是真实组织读数**。本目录不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key；**不提供法律意见或合规结论**。

本目录是方向 C 第 6 章（C6）《合规与风险》的 C 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/compliance-risk/`；本目录只做三件 C 侧的事：

1. **串场演练**（`compliance_drill.py --mode run`）：只读调用公共模块六个子命令（`license`、`label`、`safety`、`risk`、`incident`、`review`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`compliance_drill.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本，六阶段均 `fail`、退出码 1；默认 `--mode run` 的 `review` 为 `ok_with_skip` 退 1，空夹具为 `skip` 退 1；不改公共夹具源。**副本与子命令对应**：

   | 副本文件 | 给哪个子命令 | 预置缺陷 | 预期 |
   |---|---|---|---|
   | `fixture_license_bad.json` | `license` | 许可不明仍允许、用途越界、非商用/有限使用与商用/再分发冲突、缺 `share_alike`、证据为空、未放行 | `fail`，退出码 1 |
   | `fixture_label_bad.json` | `label` | 缺可见标识、元数据缺字段且未披露、生成记录缺字段 | `fail`，退出码 1 |
   | `fixture_content_safety_bad.json` | `safety` | 高风险未人工复核、注入疑似自动放行、未知类别、拦截缺原因与证据 | `fail`，退出码 1 |
   | `fixture_risk_bad.json` | `risk` | 评分与公式不符、高风险无缓解/无 owner、残余未降、缺复核日期、待法务无到期日 | `fail`，退出码 1 |
   | `fixture_incident_bad.json` | `incident` | 类型非法、缺受影响方、时间线倒挂、根因无证据、报告决策缺字段、纠正措施缺负责人/验证 | `fail`，退出码 1 |
   | `fixture_review_bad.json` | `review` | 缺复核人/台账责任人、版本不一致、逾期、阻断项无整改、例外无到期日、待法务无 owner/due | `fail`，退出码 1 |

   改完副本用单阶段重跑：`python compliance_drill.py --mode run --stages license --license-ledger out/defects/fixture_license_bad.json`（`label`/`safety`/`risk`/`incident`/`review` 类推，各自传 `--label-ledger`/`--safety-cases`+`--taxonomy`/`--risk-assessment`/`--incident-report`/`--review-ledger`）。
3. **练习起点**（`practice.py` + `tests/test_c06.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不引用已登记教学数据读数。
- 默认夹具里 `review` 为 `ok_with_skip`（一条 `not_reviewed`、一条 `pending_legal_review` 跳过），这是公共夹具的既定行为；其余五个为 `ok`。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；`out/` 已在 `.gitignore` 中忽略，不提交仓库、不发布。
- L1/L2 不调用真实法务、备案、内容审核或标识服务，不联网、不要求 Docker；真实部分属 L3 地图，未实现、未验证。
- 本目录只做工程记录与离线校验，不提供法律意见、不给出合规结论；`skip` 不算通过。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c06
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。

## 2. 命令链与预期输出

在 `code/shiguang/track-c/c06` 目录执行（默认参数指向公共模块 `../../common/compliance-risk/fixtures/` 的测试夹具）：

```powershell
python compliance_drill.py --mode run
python compliance_drill.py --mode run --stages license,label,safety,risk,incident
python compliance_drill.py --mode run --stages license --license-ledger out/does_not_exist.json
python compliance_drill.py --mode defects
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/compliance-risk/fixtures/...`（从 `c06` 出发：`track-c/c06` → `shiguang` → `common`）。`compliance_drill.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-c/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python compliance_drill.py --mode run`：退出码 1，`status="ok_with_skip"`；`summary` 为 6 阶段；`license`、`label`、`safety`、`risk`、`incident` 为 `ok`；`review` 为 `ok_with_skip`（`not_reviewed` 与 `pending_legal_review` 两条跳过），**退出码 1**。
- `python compliance_drill.py --mode run --stages license,label,safety,risk,incident`：退出码 0，`status="ok"`；`license` 阶段 `item_count=4`；`safety` 阶段 `case_count=4`；`risk` 阶段 `high_risks=["CX-risk-001","CX-risk-003"]`；`incident` 阶段 `incident_id="CX-incident-ok"`、`reporting_decision="not_required"`、`completeness=1.0`。
- `python compliance_drill.py --mode run --stages license --license-ledger out/does_not_exist.json`：退出码 2，`status="error"`，该阶段 `returncode=2`。
- `python compliance_drill.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；六阶段均为 `fail`（`returncode=1`）；`review` 的 `overdue=["CX-item-101"]`、`blocked=["CX-item-102"]`；总体 `status="fail"`、退出码 1。
- 退出码约定：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；2 参数/输入/公共模块缺失（`error`）。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 许可与授权链、标识与披露、内容安全、风险评估、合规事件、复核台账 | `common/compliance-risk/{license_ledger,content_label,content_safety,risk_assess,incident_report,compliance_review}.py` | 只读调用 |
| 缺陷副本构造 | — | `compliance_drill.py prepare_defects` 写 `out/defects/` |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`license_decision`（许可台账条目 → 允许/待复核/阻断）、`label_missing_fields`（标识记录 + `label_policy` → 缺失项列表）、`risk_levels`（风险项 + 显式 `scoring` → 分、残余分与高低等级）、`review_needs_action`（复核条目 + 复核日期 → 阻断原因列表）。输入输出约定见 docstring（`exception` 四键缺失或为空字符串都算 `exception_incomplete`）；实现后 `pytest` 断言自动生效。

工程门跑完后，在 `review-record.md` 的 `## 本次运行记录` 小节写清命令、结果、未验证项与日期；`RUNS.md` 只列预期输出与未验证项，实际记录统一写在这里。
