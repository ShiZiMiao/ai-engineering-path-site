# A16 合规与风险：上线前串场演练、缺陷副本、launch-review 建议与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/compliance-risk/fixtures/` 的许可台账、标识/披露记录、内容安全案例清单、风险评估、合规事件记录与复核台账夹具都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；`label_policy`、`scoring`、复核周期与教学类别是**示例参数，不是法律要求、不是合规结论、不替代法务与发布决策**。本目录不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key；**不提供法律意见或合规结论**。

本目录是方向 A 第 16 章（A16）《合规与风险》的 A 册专属薄封装与练习。六个检查能力的唯一实现在公共模块 `code/shiguang/common/compliance-risk/`；本目录只做三件 A 侧的事：

1. **串场演练**（`app_compliance.py --mode run`）：只读调用公共模块六个子命令（`license`、`label`、`safety`、`risk`、`incident`、`review`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **缺陷副本演练**（`app_compliance.py --mode defects`）：把缺陷夹具复制到 `out/defects/` 副本，六阶段均 `fail`、退出码 1；默认 `--mode run` 的 `review` 为 `ok_with_skip` 退 1；不改公共夹具源。**副本与子命令对应**：

   | 副本文件 | 给哪个子命令 | 预置缺陷 | 预期 |
   |---|---|---|---|
   | `fixture_license_bad.json` | `license` | 许可不明仍允许、用途越界、非商用/有限使用与商用/再分发冲突、缺 `share_alike`、证据为空、未放行 | `fail`，退出码 1 |
   | `fixture_label_bad.json` | `label` | 缺可见标识、元数据缺字段且未披露、生成记录缺字段 | `fail`，退出码 1 |
   | `fixture_content_safety_bad.json` | `safety` | 高风险未人工复核、注入疑似自动放行、未知类别、拦截缺原因与证据 | `fail`，退出码 1 |
   | `fixture_risk_bad.json` | `risk` | 评分与公式不符、高风险无缓解/无 owner、残余未降、缺复核日期、待法务无到期日 | `fail`，退出码 1 |
   | `fixture_incident_bad.json` | `incident` | 类型非法、缺受影响方、时间线倒挂、根因无证据、报告决策缺字段、纠正措施缺负责人/验证 | `fail`，退出码 1 |
   | `fixture_review_bad.json` | `review` | 缺复核人/台账责任人、版本不一致、逾期、阻断项无整改、例外无到期日、待法务无 owner/due | `fail`，退出码 1 |

   改完副本用单阶段重跑：`python app_compliance.py --mode run --stages license --license-ledger out/defects/fixture_license_bad.json`（`label`/`safety`/`risk`/`incident`/`review` 类推，各自传 `--label-ledger`/`--safety-cases`+`--taxonomy`/`--risk-assessment`/`--incident-report`/`--review-ledger`）。
3. **上线前合规自检**（`app_compliance.py --mode launch-review`）：把六组正常夹具与 `contract.json` 复制到 `out/launch-review/`，按 `license → label → safety → risk → incident → review` 顺序运行并写 `out/launch-review/summary.json`；`recommendation` 四档——任一 `fail` → `blocked`；含 `ok_with_skip`/`skip` → `pending_confirmation`（跳过不算通过）；全 `ok` → `all_ok_requires_human_gate`（工程自检通过≠合规结论，仍需人工复核与 A13 发布门）；`error`/退 2 → `error` 单列。**建议文案不出现“合规通过/已合规/允许上线”**。`--keep-launch-review` 只在 `--mode launch-review` 下生效，复用已有副本、不重写手工改动；与 `--mode run` 混用或副本缺失均退 2；`--mode launch-review` 显式传 `--stages` 按参数错误退 2。
4. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `a16/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 默认夹具里 `review` 为 `ok_with_skip`（一条 `not_reviewed`、一条 `pending_legal_review` 跳过），这是公共夹具的既定行为；其余五个为 `ok`。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- L1/L2 不调用真实法务、备案、内容审核或标识服务，不联网、不要求 Docker；真实部分属 L3 地图，未实现、未验证。
- 本目录只做工程记录与离线校验，不提供法律意见、不给出合规结论；`skip` 不算通过；`all_ok_requires_human_gate` 也不是发布决定。
- 用户数据人工核对五项（采集范围、留存期、访问控制、脱敏、授权）是人工清单，工具不校验；A 侧来源按名称回链 A5/A13 请求日志、A15 追踪/实验记录、A12 评测集。
- 公共正文中的发布门、日志/追踪在本册指 A13《Docker、Linux 与上线部署》与 A5《FastAPI 后端》请求日志 / A15《监控与 MLOps》Trace/Span。
- 不调用 A12 回归门禁脚本与 A13 发布门禁脚本；不复制 b14 `release_compliance.py` / c06 `compliance_drill.py`。

## 1. 安装（Windows PowerShell）

公共包与本目录各建一次 `.venv`，两条路按顺序走：先在公共包建环境、跑六子命令，再回到本目录建环境、跑 `app_compliance.py` 与 `pytest`。

先从仓库根进公共包跑六子命令（路径、命令与预期见 `code/shiguang/common/compliance-risk/README.md`）：

```powershell
cd code/shiguang/common/compliance-risk
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

再从仓库根回本目录建环境跑编排与练习：

```powershell
cd code/shiguang/track-a/a16
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。两个 `.venv` 互不影响，各自被 `.gitignore` 忽略。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a16` 目录执行（默认参数指向公共模块 `../../common/compliance-risk/fixtures/` 的测试夹具）：

```powershell
python app_compliance.py --mode run
python app_compliance.py --mode run --stages license,label,safety,risk,incident
python app_compliance.py --mode run --stages license --license-ledger out/does_not_exist.json
python app_compliance.py --mode defects
python app_compliance.py --mode launch-review
python app_compliance.py --mode launch-review --keep-launch-review
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/compliance-risk/fixtures/...`（从 `a16` 出发：`track-a/a16` → `shiguang` → `common`）。`app_compliance.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-a/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python app_compliance.py --mode run`：退出码 1，`status="ok_with_skip"`；`summary` 为 6 阶段；`license`、`label`、`safety`、`risk`、`incident` 为 `ok`；`review` 为 `ok_with_skip`（`not_reviewed` 与 `pending_legal_review` 两条跳过），**退出码 1**。
- `python app_compliance.py --mode run --stages license,label,safety,risk,incident`：退出码 0，`status="ok"`；`license` 阶段 `item_count=4`；`safety` 阶段 `case_count=4`；`risk` 阶段 `high_risks=["CX-risk-001","CX-risk-003"]`；`incident` 阶段 `incident_id="CX-incident-ok"`、`reporting_decision="not_required"`、`completeness=1.0`。
- `python app_compliance.py --mode run --stages license --license-ledger out/does_not_exist.json`：退出码 2，`status="error"`，该阶段 `returncode=2`。
- `python app_compliance.py --mode defects`：先把副本写入 `out/defects/`，再跑六步；六阶段均为 `fail`（`returncode=1`）；`review` 的 `overdue=["CX-item-101"]`、`blocked=["CX-item-102"]`；总体 `status="fail"`、退出码 1。
- `python app_compliance.py --mode launch-review`：副本写入 `out/launch-review/` 并写 `summary.json`；`status="ok_with_skip"`、`recommendation="pending_confirmation"`、退出码 1；`suggestion` 与 `example_notice` 带“工程自检通过≠合规结论，仍需人工复核与 A13 发布门”。只有六个阶段全部 `ok` 时 `recommendation` 才为 `all_ok_requires_human_gate`（仍需人工与 A13 发布门，不是发布决定）。
- `--mode launch-review --keep-launch-review`：不重写 `out/launch-review/`，直接复用已有副本（包含手工改动）；副本缺失时退出码 2 并提示先跑一次 `--mode launch-review`；`--keep-launch-review` 与 `--mode run` 混用按参数错误退出 2。
- 手工改完副本后用单阶段命令重跑：`python app_compliance.py --mode run --stages license --license-ledger out/launch-review/fixture_license_ok.json` 一类命令；**不要重跑 `--mode launch-review`**（会覆盖手工改动），要么单阶段重跑，要么用 `--keep-launch-review`。
- 退出码约定：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；2 参数/输入/公共模块缺失（`error`）。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。`--stages` 只在 `--mode run`/`--mode defects` 生效；`--mode launch-review` 显式传入 `--stages` 按参数错误退 2。

**退出码两层口径**：公共 `main.py` 正常/失败输出 JSON `status`（`ok`/`ok_with_skip`/`skip`/`fail`）并退 0/1；参数、输入、契约错误走标准错误输出（stderr）`error:` 退 2（**无** JSON `status="error"`）。`app_compliance.py` 汇总层：`status` 为 `ok`（全阶段通过，退 0）、`ok_with_skip`/`skip`/`fail`（退 1）、`error`（参数/输入/公共模块缺失，退 2）。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 许可与授权链、标识与披露、内容安全、风险评估、合规事件、复核台账 | `common/compliance-risk/{license_ledger,content_label,content_safety,risk_assess,incident_report,compliance_review}.py` | 只读调用 |
| 缺陷副本与 launch-review 副本构造 | — | `app_compliance.py prepare_defects` / `prepare_launch_review` 写 `out/` |
| 上线前建议档位 | — | `app_compliance.py launch_recommendation`（只看公共 `status`） |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`launch_recommendation`（六阶段 status → `all_ok_requires_human_gate`/`pending_confirmation`/`blocked`/`error`）、`label_missing_fields`（标识记录 + `label_policy` → 缺失项列表）、`risk_levels`（风险项 + 显式 `scoring` → 分、残余分与高低等级）、`user_data_gaps`（用户数据人工核对五项 → 缺项列表）。输入输出约定见 docstring；实现后 `pytest` 断言自动生效。`pytest` 里的 4 条 skipped 来自这四个未实现的 TODO，属正常现象，不是环境问题；正文必做 8 也点名了它们。

工程门跑完后，把命令、结果、未验证项与日期记到你自己的 `out/my-runs.md` 或 `review-record.md` 的副本里，**不要改仓库里的 `RUNS.md` 或 `review-record.md`**（它们记录的是作者/调度方的实跑）。

## 5. 边界与未验证项

- 不重讲基础册第 33/47/50/60/62 章同层；不展开 A4 护栏、A5 鉴权、A9 上传、A11 清洗标注、A12 评测方法、A13 镜像/反代/CI、A14 推理基线、A15 监控与门禁实现、A17 发布助手；A4 技术护栏与 A16 合规记录分工；E4 自含法规、红队与治理，不替代；真实法务/备案/审核服务属 L3 地图，未验证。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实法务/审核服务。实际输出以本机复跑为准。
- 写作时主流做法：把来源、许可与授权、义务和证据登进台账，对生成内容做可见标识、元数据与披露，用教学类别与人工复核处理内容风险，以显式评分评估风险并留缓解与复核记录，事件按报告决策、证据保全与纠正措施留痕，台账跟踪责任人、版本与到期日；本文不提供法律意见或合规结论；工具与监管实践 2–3 年一变，请查最新官方文档：NIST AI RMF <https://www.nist.gov/itl/ai-risk-management-framework>、OECD AI Principles <https://oecd.ai/en/ai-principles>、UNESCO <https://www.unesco.org/en/artificial-intelligence/recommendation-ethics>、OWASP LLM Top 10 <https://genai.owasp.org/llm-top-10/>；法规入口回链基础册第 33 章。
