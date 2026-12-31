# A20 简历与项目讲述：静态 JSON 夹具上的简历条目、STAR 与追问证据对齐检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `RB`（简历项目条目）、`ST`（STAR 讲述）、`FQ`（常见追问）；其中 `RB`/`ST` 与 B 册同题章 b16 的 `RB`/`ST` 同义，分册分目录独立构造，`FQ` 为 A 册常见追问前缀，不 import、不复制、不引用 `code/shiguang/track-b/b16/` 任何文件。每个夹具文件都带 `_notice` 字段；阈值、时间窗、状态是**示例参数，不是招聘标准、不是公司流程、不是面试或录用结论**。本目录不联网、不调用代码托管/招聘/面试/ATS 平台 API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 A 第 20 章（A20）《简历与项目讲述》的专属代码：简历项目条目与量化四件套检查（`bullets`）、STAR 项目讲述检查（`star`）、常见追问与证据对齐检查（`followups`）、三阶段汇总（`summary`）、离线自检（`check`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-a/a20/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── resume_story.py          # 检查函数与 CLI：bullets / star / followups / summary
├── main.py                  # 本地 CLI 入口（含 check 自检）
├── practice.py              # 5 个练习 TODO；不做时自动 skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── resume_ok.json / resume_bad.json
│   ├── star_ok.json / star_bad.json
│   └── followups_ok.json / followups_bad.json
├── artifacts/               # 构造示例工件文件（只读，供证据位置解析）
│   ├── README.md / eval_report.md / launch_record.md / data_card.md
│   └── feedback_notes.md / cost_table.md / compliance_register.md
├── tests/
│   ├── test_a20.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
├── DATA_CARD.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非运行时生成；无 `GEN_SEED` |
| 前缀 | `RB`（条目 `bullet_id`）、`ST`（STAR `star_id`）、`FQ`（追问 `followup_id`）；`RB`/`ST` 与 b16 同义，分册分目录独立构造；`FQ` 为 A 册前缀 |
| 声明的字段 | 每个夹具文件都有 `_notice`：静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，不进入案例圣经；示例参数不是招聘标准或公司流程 |
| 夹具结构 | 条目：`bullet_id`、`project`、`role`、`scope`、`role_basis`（`independent`/`on_existing_baseline`/`reproduce`）、`action`、`result`、`baseline`、`metric_definition`、`window`、`evidence`（`artifact`+`locator` 列表）、`limitation`、`status`（`verified`/`unverified`）、`unverified_note`；STAR：`star_id`、`project_ref`、`situation`、`task`、`action`、`result`、`result_conclusion`、`role`、`evidence`、`can_say`、`cannot_say`、`unverified`、`one_minute`（`situation`/`task`/`action`/`result`/`result_conclusion`）、`status`；不出现 `learning` 字段；追问：`followup_id`、`bullet_ref`、`category`（九类之一）、`question`、`question_topic`（须与 `category` 一致）、`answer`、`evidence`、`limitation`、`status`（`answered`/`partial`/`unverified`）、`unverified_note` |
| 判定规则 | 条目：必需字段与四件套（`baseline`/`metric_definition`/`window`/`evidence`）齐全、`role_basis` 合法、证据文件与锚点可解析、`role`/`result` 不含角色夸大词与过度声称词、`verified` 计入 `passed`、`unverified` 须写 `unverified_note` 并记 `skip`；区间/样本量不设字段、不因缺区间判 `fail`。STAR：S/T/A/R 四段、`role`、`evidence`、`result_conclusion`、`can_say`/`cannot_say`/`unverified`、`one_minute` 齐全且 `one_minute.result_conclusion` 与 `result_conclusion` 一致；缺段/缺证据/两版不一致/角色夸大/过度声称失败；不检查 Learning。追问：`category` 与 `question_topic` 在九类内且一致、`bullet_ref` 以 `RB` 开头、`answer`/`limitation`/`evidence` 齐全；`answered`/`partial` 计入 `passed`、`unverified` 须写 `unverified_note` 并记 `skip`；类别未知、`topic_mismatch`、缺字段、`unverified` 缺说明失败。`summary`：任一 `fail`→`fail`；含 `ok_with_skip`/`skip` 且无 `fail`→`ok_with_skip`；全 `ok`→`ok` |
| 证据解析 | `evidence` 的 `artifact` 相对本目录解析，`locator` 以 `#` 开头或直接给锚点名；`.md` 的锚点按标题文字匹配，文件缺失记 `artifact_not_found`、锚点缺失记 `locator_not_found`；只查非空不算通过 |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `example_params.window_days`（正整数的示例参数）与 `bullets`/`star`/`followups` 三段；契约缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实投递、招聘、面试或录用流程；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是模型评测、招聘结论、面试结果或录用结论；不写就业承诺、薪资、公司面经；不 import 或重跑 A17/A18/A19，不引用 `track-b/b16` |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-a/a20
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-a/a20
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`resume_story.py` 与 `main.py` 五个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-a/a20` 目录执行：

```powershell
cd code/shiguang/track-a/a20
python main.py bullets
python main.py star
python main.py followups
python main.py summary
echo $LASTEXITCODE
python main.py bullets --fixture fixtures/resume_bad.json
python main.py bullets --fixture out/does_not_exist.json
python main.py summary --out out/summary.json
python main.py check
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `bullets`：退出码 1，`status="ok_with_skip"`，`passed=2`（`RB0001`、`RB0002` 为 `verified`），`skipped` 含 `RB0003`（`unverified`，原因取 `unverified_note`），`failed=[]`。`ok_with_skip` 不是全通过。
- `star`：退出码 0，`status="ok"`，`passed=1`，`failed=[]`。
- `followups`：退出码 1，`status="ok_with_skip"`，`passed=4`，`skipped` 含 `FQ0002`（`unverified`）。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"bullets":"ok_with_skip","star":"ok","followups":"ok_with_skip"}`。
- 缺陷夹具 `bullets --fixture fixtures/resume_bad.json`：退出码 1，`status="fail"`，`failed` 含 `RB9001`（`missing_baseline`、`overclaim_marker`）、`RB9002`（`role_overclaim`、`missing_scope`、`overclaim_marker`、`missing_evidence`、`missing_limitation`）、`RB9003`（`missing_metric_definition`、`missing_window`、`artifact_not_found`、`unverified_without_note`）；`star` 与 `followups` 缺陷夹具同理（`star` 含 `missing_situation`、`missing_result`、`missing_role`、`missing_evidence`、`missing_cannot_say`、`short_version_mismatch`、`role_overclaim`、`overclaim_marker`、`artifact_not_found`；`followups` 含 `missing_bullet_ref`、`missing_answer`、`invalid_category`、`invalid_question_topic`、`unverified_without_note`、`topic_mismatch`、`artifact_not_found`）。
- 参数/输入/夹具错误：stderr 输出 `error:`，退出码 2，不输出 JSON。
- `python main.py check`：逐项 `[PASS]`/`[FAIL]`，最后 `check 汇总：10/10 通过`，退出码 0；这不是模型评测、招聘结论、面试结果或录用结论。
- `python -m pytest -q`：`practice.py` 5 个 TODO 未实现时 `tests/test_practice.py` 5 条 `skipped` 属正常，不是环境问题。

副本先红后绿（不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\resume_ok.json, fixtures\star_ok.json, fixtures\followups_ok.json, fixtures\contract.json out\copy\
python main.py summary --fixtures out/copy
# 用编辑器把 out\copy\resume_ok.json 中 RB0001 的 baseline 改为空字符串后：
python main.py bullets --fixtures out/copy
# 预期：status="fail"、failed 含 missing_baseline、退出码 1
```

bash：

```bash
mkdir -p out/copy
cp fixtures/resume_ok.json fixtures/star_ok.json fixtures/followups_ok.json fixtures/contract.json out/copy/
python main.py summary --fixtures out/copy
```

## 5. 练习

`practice.py` 有 5 个 TODO：`bullet_gaps`、`star_gaps`、`followup_gaps`、`align_followups`、`combine_status`，约定见 docstring（与 `resume_story.py` 同源）；未实现时 `tests/test_practice.py` 5 条断言自动 `skipped`，属正常，不是环境问题；实现一个删掉对应 skip 即可看到断言通过。

## 6. 数据与边界提示

- `fixtures/` 全部是**静态 JSON 测试夹具**，不是数据集、不是招聘材料/面试记录，不进入案例圣经；时间窗、状态与示例参数不是招聘标准或公司流程；`artifacts/` 是对应的构造示例工件文件，证据里的 `artifacts/...` 与锚点都能打开核对。
- 夹具示例用独立构造项目名（“构造示例项目”），不挂到发布助手、工单 Agent 等已命名项目上；正文回链 A 册项目时只指方向与工件类别，不写读数。
- 量化四件套（`baseline`/`metric_definition`/`window`/`evidence`）必填，区间/样本量只在有评测协议时补，不因缺区间判 `fail`；STAR 只查 S/T/A/R 四段，不检查 Learning。
- 真实投递、ATS 与面试流程属章末 L3 地图，**未验证**；本目录不代替 A19 的证据链与作品集检查，不重讲 A12–A19 的实现。
