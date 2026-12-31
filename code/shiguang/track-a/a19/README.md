# A19 上线、复盘与作品集：静态 JSON 夹具上的上线清单、复盘、证据链与作品集检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `LK`（清单项）、`RR`（复盘记录与行动项）、`EC`（结论）、`PS`（作品集入口与项目故事命名空间）；作品集夹具沿用固定 `slot` 值 `repo`/`report`/`article`/`demo`，不新增前缀。每个夹具文件都带 `_notice` 字段；阈值、窗口、期限与状态是**示例参数，不是平台流程、不是招聘标准、不是上线或就业结论**。本目录不联网、不调用代码托管/站点/云/招聘/面试平台 API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 A 第 19 章（A19）《上线、复盘与作品集》的专属代码：上线清单检查（`checklist`）、上线复盘与行动项检查（`retro`）、结论/证据链检查（`claims`）、作品集四入口与项目故事检查（`portfolio`）、四阶段汇总（`summary`）、离线自检（`check`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-a/a19/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── launch_review.py         # 检查函数与 CLI：checklist / retro / claims / portfolio / summary
├── main.py                  # 本地 CLI 入口（含 check 自检）
├── practice.py              # 5 个练习 TODO；不做时自动 skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── launch_plan_ok.json / launch_plan_bad.json
│   ├── retro_ok.json / retro_bad.json
│   ├── claims_ok.json / claims_bad.json
│   └── portfolio_ok.json / portfolio_bad.json
├── artifacts/               # 构造示例工件文件（只读，供证据位置解析）
│   ├── README.md / data_card.md / eval_report.md / release_record.md
│   ├── rollback_plan.md / monitoring.md / compliance_register.md
│   └── feedback_summary.md / launch_record.md / retro.md
├── tests/
│   ├── test_a19.py          # 主测试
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
| 前缀 | `LK`（清单项 `item_id`）、`RR`（复盘 `retro_id` 与行动项 `action_id`）、`EC`（结论 `claim_id`）、`PS`（作品集 `project_id`）；作品集入口沿用固定 `slot` 值 `repo`/`report`/`article`/`demo` |
| 声明的字段 | 每个夹具文件都有 `_notice`：静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，不进入案例圣经；示例参数不是平台流程或招聘标准 |
| 夹具结构 | 清单项：`item_id`、`category`（`data`/`evaluation`/`release_gate`/`deploy_rollback`/`monitoring`/`compliance`）、`check`、`owner`、`status`（`done`/`pending`/`na`）、`evidence`、`reason`（`na` 时必填）；复盘：`retro_id`、`window`、`conclusion`、`limitation`、`next_step`、`action_items`（`action_id`、`owner`、`due`、`verification`、`status`：`open`/`in_progress`/`closed`）；结论：`claim_id`、`claim`、`evidence`（`artifact`+`locator` 列表）、`limitation`、`can_say`、`cannot_say`、`status`（`supported`/`partial`/`unverified`）、`unverified_note`；作品集：四入口 `slot`、`path`、`run_steps`（`repo`/`demo` 必填，写本地可运行步骤或说明：README/命令/预期输出）、`answers_question`、`evidence`，以及 `project_story` 六段 + `can_say`/`cannot_say`/`unverified` |
| 判定规则 | 清单项 `category` 必须取自 `contract.json` 的六类，且六类都必须至少出现一项，未知类别或缺整类记 `fail`；`done` 必须有 `evidence`、`na` 必须写 `reason` 并记 `skip`（不算 `passed`，有 `na` 时该阶段不是 `ok`）、`pending` 记为 `pending_not_closed` 不算通过；行动项缺 `owner`/`due`/`verification` 或 `closed` 无 `verification` 失败；结论缺 `evidence`/字段位置/`limitation`/`cannot_say` 失败，`status` 三值 `supported`/`partial` 计入 `passed`、`unverified` 需写 `unverified_note` 并记 `skip`；作品集缺入口、缺 `path`、`repo`/`demo` 缺 `run_steps`、项目故事缺六段或边界字段失败；`summary`：任一 `fail`→`fail`，含 `skip` 且通过→`ok_with_skip`，全 `ok`→`ok` |
| 证据解析 | `evidence`、结论的 `artifact`、作品集 `path` 相对本目录解析：文件缺失记 `artifact_not_found`（作品集 `path` 记 `path_not_found`），`.md` 的 `#锚点` 不存在记 `locator_not_found`；只查非空不算通过。`artifacts/` 是构造示例工件，锚点等于 Markdown 标题文字 |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（四阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `checklist.categories` 与 `example_params`（`window_days`、`due_max_days` 为正整数示例参数）；契约缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实发布、上线、招聘或面试；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是上线结论、不是面试结果、不是模型评测；不写就业承诺、薪资、公司面经；不 import A17/A18、不重跑其脚本 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-a/a19
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-a/a19
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`launch_review.py` 与 `main.py` 五个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-a/a19` 目录执行：

```powershell
cd code/shiguang/track-a/a19
python main.py checklist
python main.py retro
python main.py claims
python main.py portfolio
python main.py summary
echo $LASTEXITCODE
python main.py checklist --fixture fixtures/launch_plan_bad.json
python main.py checklist --fixture out/does_not_exist.json
python main.py summary --out out/summary.json
python main.py check
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `checklist`：退出码 0，`status="ok"`，`passed=7`，`failed=[]`。
- `retro`：退出码 0，`status="ok"`，`passed=1`，`failed=[]`。
- `claims`：退出码 1，`status="ok_with_skip"`，`passed=2`（`EC0001` 为 `supported`、`EC0002` 为 `partial`，都计入 `passed`），`skipped` 含 `EC0003`（`unverified`，原因取 `unverified_note`）。`ok_with_skip` 不是全通过。
- `portfolio`：退出码 0，`status="ok"`，`passed=4`，`failed=[]`。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"checklist":"ok","retro":"ok","claims":"ok_with_skip","portfolio":"ok"}`。
- 缺陷夹具 `checklist --fixture fixtures/launch_plan_bad.json`：退出码 1，`status="fail"`，`failed` 含 `LK9001`（`done_without_evidence`、`missing_owner`）、`LK9002`（`invalid_category`）、`LK9003`（`pending_not_closed`）、`LK9004`（`na_without_reason`），并含 `categories` 的 `missing_category_<类别>` 条目；`retro`/`claims`/`portfolio` 缺陷夹具同理（`claims` 含 `missing_evidence`、`missing_limitation`、`missing_artifact_or_locator`、`unverified_without_note`；`portfolio` 含 `missing_slot`、`missing_local_run_steps`、`missing_evidence`、`missing_approach_tradeoff`、`missing_unverified`）。
- 证据打不开：把副本里的证据改成不存在的文件或锚点，应得 `artifact_not_found` 或 `locator_not_found`（如 `artifacts/eval_report.md#no_such_anchor`），退出 1；见 `tests/test_a19.py` 的 `test_evidence_files_missing_or_anchor_missing`。
- 参数/输入/夹具错误：stderr 输出 `error:`，退出码 2，不输出 JSON。
- `python main.py check`：逐项 `[PASS]`/`[FAIL]`，最后 `check 汇总：13/13 通过`，退出码 0；这不是模型评测、上线结论、招聘结论或合规审计。
- `python -m pytest -q`：`practice.py` 5 个 TODO 未实现时 `tests/test_practice.py` 5 条 `skipped` 属正常，不是环境问题。

副本先红后绿（不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\launch_plan_ok.json, fixtures\retro_ok.json, fixtures\claims_ok.json, fixtures\portfolio_ok.json, fixtures\contract.json out\copy\
python main.py summary --fixtures out/copy
# 用编辑器把 out\copy\launch_plan_ok.json 第一项的 status 改为 pending 后：
python main.py checklist --fixtures out/copy
# 预期：status="fail"、failed 含 pending_not_closed、退出码 1
```

bash：

```bash
mkdir -p out/copy
cp fixtures/launch_plan_ok.json fixtures/retro_ok.json fixtures/claims_ok.json fixtures/portfolio_ok.json fixtures/contract.json out/copy/
python main.py summary --fixtures out/copy
```

## 5. 练习

`practice.py` 有 5 个 TODO：`checklist_gaps`、`retro_action_gaps`、`claim_gaps`、`portfolio_gaps`、`combine_status`，约定见 docstring（与 `launch_review.py` 同源）；未实现时 `tests/test_practice.py` 5 条断言自动 `skipped`，属正常，不是环境问题；实现一个删掉对应 skip 即可看到断言通过。

## 6. 数据与边界提示

- `fixtures/` 全部是**静态 JSON 测试夹具**，不是数据集、不是平台上线记录/用户反馈/招聘材料，不进入案例圣经；阈值、窗口、期限与状态为示例参数；`artifacts/` 是对应的构造示例工件文件，证据里的 `artifacts/...#锚点` 都能打开核对。
- 反馈闭环机制（渠道、分类法、状态流、SLA、闭环率）归上一章；本章只读取反馈记录与行动项作为复盘与作品集素材，不重讲、不改上一章。
- 上线清单只汇总发布门、部署、监控、合规等证据，不替代发布门与合规放行。
- 作品集演示入口在 L1/L2 是本地可运行步骤或说明；真实在线演示、代码托管、站点发布与招聘/面试平台属 L3 地图，**未验证**。
