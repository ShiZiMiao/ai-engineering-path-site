# B14 合规与风险：发布前串场演练、缺陷副本、release 建议与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/compliance-risk/fixtures/` 的许可台账、标识/披露记录、内容安全案例清单、风险评估、合规事件记录与复核台账夹具都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；`label_policy`、`scoring`、复核周期与教学类别是**示例参数，不是法律要求、不是合规结论，不替代法务与发布决策**。本目录不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key；**不提供法律意见或合规结论**。

本目录是方向 B 第 14 章（B14）《合规与风险》的 B 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/compliance-risk/`；本目录只做三件 B 侧的事：

1. **串场演练**（`release_compliance.py --mode run`）：只读调用公共模块六个子命令（`license`、`label`、`safety`、`risk`、`incident`、`review`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`release_compliance.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本，六阶段均 `fail`、退出码 1；默认 `--mode run` 的 `review` 为 `ok_with_skip` 退 1；不改公共夹具源。**副本与子命令对应**：

   | 副本文件 | 给哪个子命令 | 预置缺陷 | 预期 |
   |---|---|---|---|
   | `fixture_license_bad.json` | `license` | 许可不明仍允许、用途越界、非商用/有限使用与商用/再分发冲突、缺 `share_alike`、证据为空、未放行 | `fail`，退出码 1 |
   | `fixture_label_bad.json` | `label` | 缺可见标识、元数据缺字段且未披露、生成记录缺字段 | `fail`，退出码 1 |
   | `fixture_content_safety_bad.json` | `safety` | 高风险未人工复核、注入疑似自动放行、未知类别、拦截缺原因与证据 | `fail`，退出码 1 |
   | `fixture_risk_bad.json` | `risk` | 评分与公式不符、高风险无缓解/无 owner、残余未降、缺复核日期、待法务无到期日 | `fail`，退出码 1 |
   | `fixture_incident_bad.json` | `incident` | 类型非法、缺受影响方、时间线倒挂、根因无证据、报告决策缺字段、纠正措施缺负责人/验证 | `fail`，退出码 1 |
   | `fixture_review_bad.json` | `review` | 缺复核人/台账责任人、版本不一致、逾期、阻断项无整改、例外缺到期日、待法务无 owner/due | `fail`，退出码 1 |

   改完副本用单阶段重跑：`python release_compliance.py --mode run --stages license --license-ledger out/defects/fixture_license_bad.json`（`label`/`safety`/`risk`/`incident`/`review` 类推，各自传 `--label-ledger`/`--safety-cases`+`--taxonomy`/`--risk-assessment`/`--incident-report`/`--review-ledger`）。
3. **发布前合规自检**（`release_compliance.py --mode release`）：把六组正常夹具与 `contract.json` 复制到 `out/release/`，按 `license → label → safety → risk → incident → review` 顺序运行并写 `out/release/summary.json`；`recommendation` 四档——任一 `fail` → `blocked`；含 `ok_with_skip`/`skip` → `pending_confirmation`（跳过不算通过）；全 `ok` → `all_ok_requires_human_gate`（工程自检通过≠合规结论，仍需人工复核与 B11 发布门）；`error`/退 2 → `error` 单列。**建议文案不出现“合规通过/已合规/允许上线”**。`--keep-release` 只在 `--mode release` 下生效，复用已有副本、不重写手工改动；与 `--mode run` 混用或副本缺失均退 2。
4. **练习起点**（`practice.py` + `tests/test_b14.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `b14/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 默认夹具里 `review` 为 `ok_with_skip`（一条 `not_reviewed`、一条 `pending_legal_review` 跳过），这是公共夹具的既定行为；其余五个为 `ok`。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- L1/L2 不调用真实法务、备案、内容审核或标识服务，不联网、不要求 Docker；真实部分属 L3 地图，未实现、未验证。
- 本目录只做工程记录与离线校验，不提供法律意见、不给出合规结论；`skip` 不算通过；`all_ok_requires_human_gate` 也不是发布决定。
- 公共正文中的发布门、日志/追踪在本册指 B11《Docker、Linux 与上线部署》与 B13《监控与 MLOps》；第 7 轮已把 `body.qmd` 中 5 处 `C3/C5` 内部编号改为中性表述（“接发布门与日志/追踪（对应前置章）”），并同步重建 B14/C6 生成章。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-b/b14
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-b/b14` 目录执行（默认参数指向公共模块 `../../common/compliance-risk/fixtures/` 的测试夹具）：

```powershell
python release_compliance.py --mode run
python release_compliance.py --mode run --stages license,label,safety,risk,incident
python release_compliance.py --mode run --stages license --license-ledger out/does_not_exist.json
python release_compliance.py --mode defects
python release_compliance.py --mode release
python release_compliance.py --mode release --keep-release
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/compliance-risk/fixtures/...`（从 `b14` 出发：`track-b/b14` → `shiguang` → `common`）。`release_compliance.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-b/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python release_compliance.py --mode run`：退出码 1，`status="ok_with_skip"`；`summary` 为 6 阶段；`license`、`label`、`safety`、`risk`、`incident` 为 `ok`；`review` 为 `ok_with_skip`（`not_reviewed` 与 `pending_legal_review` 两条跳过），**退出码 1**。
- `python release_compliance.py --mode run --stages license,label,safety,risk,incident`：退出码 0，`status="ok"`；`license` 阶段 `item_count=4`；`safety` 阶段 `case_count=4`；`risk` 阶段 `high_risks=["CX-risk-001","CX-risk-003"]`；`incident` 阶段 `incident_id="CX-incident-ok"`、`reporting_decision="not_required"`、`completeness=1.0`。
- `python release_compliance.py --mode run --stages license --license-ledger out/does_not_exist.json`：退出码 2，`status="error"`，该阶段 `returncode=2`。
- `python release_compliance.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；六阶段均为 `fail`（`returncode=1`）；`review` 的 `overdue=["CX-item-101"]`、`blocked=["CX-item-102"]`；总体 `status="fail"`、退出码 1。
- `python release_compliance.py --mode release`：副本写入 `out/release/` 并写 `summary.json`；`status="ok_with_skip"`、`recommendation="pending_confirmation"`、退出码 1；`suggestion` 与 `example_notice` 带“工程自检通过≠合规结论，仍需人工复核与 B11 发布门”。只有六个阶段全部 `ok` 时 `recommendation` 才为 `all_ok_requires_human_gate`（仍需人工与 B11 发布门，不是发布决定）。
- `--mode release --keep-release`：不重写 `out/release/`，直接复用已有副本（包含手工改动）；副本缺失时退出码 2 并提示先跑一次 `--mode release`；`--keep-release` 与 `--mode run` 混用按参数错误退出 2。
- 手工改完副本后用单阶段命令重跑：`python release_compliance.py --mode run --stages license --license-ledger out/release/fixture_license_ok.json` 一类命令；**不要重跑 `--mode release`**（会覆盖手工改动），要么单阶段重跑，要么用 `--keep-release`。
- 退出码约定：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；2 参数/输入/公共模块缺失（`error`）。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。`--stages` 只在 `--mode run`/`--mode defects` 生效；`--mode release` 显式传入 `--stages` 按参数错误退 2。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 许可与授权链、标识与披露、内容安全、风险评估、合规事件、复核台账 | `common/compliance-risk/{license_ledger,content_label,content_safety,risk_assess,incident_report,compliance_review}.py` | 只读调用 |
| 缺陷副本与 release 副本构造 | — | `release_compliance.py prepare_defects` / `prepare_release` 写 `out/` |
| 发布前建议档位 | — | `release_compliance.py release_recommendation`（只看公共 `status`） |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`release_gate`（六阶段 status → `all_ok_requires_human_gate`/`pending_confirmation`/`blocked`/`error`）、`license_decision`（许可台账条目 → 允许/待复核/阻断）、`risk_levels`（风险项 + 显式 `scoring` → 分、残余分与高低等级）、`user_data_gaps`（用户数据人工核对五项 → 缺项列表）。输入输出约定见 docstring；实现后 `pytest` 断言自动生效。

工程门跑完后，在 `review-record.md` 的 `## 本次运行记录` 小节写清命令、结果、未验证项与日期；`RUNS.md` 只列预期输出与未验证项，实际记录统一写在这里。

## 5. 边界与未验证项

- 不重讲基础册第 33/47/50/60/62 章同层；不展开 B1/B2/B4/B8/B11/B12/B13 已讲内容；跨册安全/对齐边界只在 L3 边界段点名；扩展册 E4 自含法规、红队与治理，不替代；真实法务/备案/审核服务属 L3 地图，未验证。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实法务/审核服务。`RUNS.md` 与 `review-record.md` 在写作环境中未执行命令，全部标“未跑/未验证”；调度方复跑后回填。
- 写作时主流做法：把来源、许可与授权、义务和证据登进台账，对生成内容做可见标识、元数据与披露，用教学类别与人工复核处理内容风险，以显式评分评估风险并留缓解与复核记录，事件按报告决策、证据保全与纠正措施留痕，台账跟踪责任人、版本与到期日；本文不提供法律意见或合规结论；工具与监管实践 2–3 年一变，请查最新官方文档：NIST AI RMF <https://www.nist.gov/itl/ai-risk-management-framework>、OECD AI Principles <https://oecd.ai/en/ai-principles>、UNESCO <https://www.unesco.org/en/artificial-intelligence/recommendation-ethics>、OWASP LLM Top 10 <https://genai.owasp.org/llm-top-10/>；法规入口回链基础册第 33 章。
