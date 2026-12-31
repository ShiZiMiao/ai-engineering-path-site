# B15 上线、复盘与作品集：静态 JSON 夹具上的上线清单、复盘、证据链与作品集检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `LP`（清单项）、`RT`（复盘记录与行动项）、`CL`（结论）；作品集夹具沿用固定 `slot` 值 `repo`/`report`/`article`/`demo`，不新增前缀。每个夹具文件都带 `_notice` 字段；阈值、窗口、到期与状态是**示例参数，不是平台流程、不是招聘标准、不是上线或就业结论**。本目录不联网、不调用招聘/面试/云平台 API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 B 第 15 章（B15）《上线、复盘与作品集》的专属代码：上线清单检查（`checklist`）、上线复盘与行动项检查（`retro`）、结论/证据链检查（`claims`）、作品集四入口与项目故事检查（`portfolio`）、四阶段汇总（`summary`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-b/b15/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── launch_review.py         # CLI：checklist / retro / claims / portfolio / summary
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── fixture_launch_plan.json / _bad.json
│   ├── fixture_retro.json / _bad.json
│   ├── fixture_claims.json / _bad.json
│   └── fixture_portfolio.json / _bad.json
├── tests/
│   ├── test_b15.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非运行时生成；无 `GEN_SEED` |
| 前缀 | `LP`（清单项 `item_id`）、`RT`（复盘 `retro_id` 与行动项 `action_id`）、`CL`（结论 `claim_id`）；作品集夹具沿用固定 `slot` 值 `repo`/`report`/`article`/`demo`，不新增前缀 |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集；示例参数不是平台流程或招聘标准 |
| 夹具结构 | 清单项：`item_id`、`category`（`data`/`evaluation`/`release_gate`/`rollback`/`monitoring`/`compliance`）、`check`、`owner`、`status`（`done`/`pending`/`na`）、`evidence`、`reason`（`na` 时必填）；复盘：`retro_id`、`window`、`conclusion`、`limitation`、`next_step`、`action_items`（`action_id`、`owner`、`due`、`verification`、`status`：`open`/`in_progress`/`closed`）；结论：`claim_id`、`claim`、`evidence`（`artifact`+`locator` 列表）、`limitation`、`can_say`、`cannot_say`、`status`（`supported`/`partial`/`unverified`）、`unverified_note`；作品集：四入口 `slot`、`path`、`run_steps`（`repo`/`demo` 必填，写本地可运行步骤或说明：README/命令/预期输出）、`answers_question`、`evidence`，以及 `project_story` 六段 + `can_say`/`cannot_say`/`unverified` |
| 判定规则 | 清单项 `category` 必须取自 `contract.json` 的六类（`data`/`evaluation`/`release_gate`/`rollback`/`monitoring`/`compliance`），且六类都必须至少出现一项，未知类别或缺整类记 `fail`；`done` 必须有 `evidence`、`na` 必须写 `reason` 并记 `skip`（不算 `passed`，有 `na` 时该阶段不是 `ok`）、`pending` 不算通过；行动项缺 `owner`/`due`/`verification` 或 `closed` 无 `verification` 失败；结论缺 `evidence`/字段位置/`limitation`/`cannot_say` 失败，`status` 三值 `supported`/`partial` 计入 `passed`、`unverified` 需写 `unverified_note` 并记 `skip`；作品集缺入口、缺 `path`、`repo`/`demo` 缺 `run_steps`、项目故事缺六段或边界字段失败；`summary`：任一 `fail`→`fail`，含 `skip` 且通过→`ok_with_skip`，全 `ok`→`ok` |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（四阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `checklist.categories` 与 `example_params`（`window_days`、`due_max_days` 为正整数授课示例参数）；契约缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实发布、面试或招聘；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是上线结论、不是面试结果、不是模型评测；不写就业承诺、薪资、公司面经 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b15
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b15
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`launch_review.py` 五个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-b/b15` 目录执行：

```powershell
cd code/shiguang/track-b/b15
python launch_review.py checklist
python launch_review.py retro
python launch_review.py claims
python launch_review.py portfolio
python launch_review.py summary
echo $LASTEXITCODE
python launch_review.py checklist --fixture fixtures/fixture_launch_plan_bad.json
python launch_review.py checklist --fixture out/does_not_exist.json
python launch_review.py summary --out out/summary.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `checklist`：退出码 0，`status="ok"`，`passed=7`，`failed=[]`。
- `retro`：退出码 0，`status="ok"`，`passed=1`，`failed=[]`。
- `claims`：退出码 1，`status="ok_with_skip"`，`passed=2`（`CL0001` 为 `supported`、`CL0002` 为 `partial`，都计入 `passed`），`skipped` 含 `CL0003`（`unverified`，原因取 `unverified_note`）。`ok_with_skip` 不是全通过。
- `portfolio`：退出码 0，`status="ok"`，`passed=4`，`failed=[]`。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"checklist":"ok","retro":"ok","claims":"ok_with_skip","portfolio":"ok"}`。
- 缺陷夹具 `checklist --fixture fixtures/fixture_launch_plan_bad.json`：退出码 1，`status="fail"`，`failed` 含 `LP9001`（`done_without_evidence`、`missing_owner`）、`LP9003`（`pending_not_closed`）、`LP9004`（`na_without_reason`）；`retro`/`claims`/`portfolio` 缺陷夹具同理；清单里出现未知类别记 `invalid_category`、缺整类记 `missing_category_<类别>`。
- 副本先红后绿（不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\fixture_launch_plan.json,fixtures\fixture_retro.json,fixtures\fixture_claims.json,fixtures\fixture_portfolio.json out\copy\
notepad out\copy\fixture_launch_plan.json   # 把第一项的 "status": "done" 改成 "status": "pending" 并保存
python launch_review.py summary --fixtures out/copy
echo $LASTEXITCODE
```

用编辑器把 `out\copy\fixture_launch_plan.json` 里第一项改为 `"status": "pending"` 后，`summary` 应为 `status="fail"`、退出码 1；改回 `"done"` 再跑，恢复 `status="ok_with_skip"`、退出码 1（`claims` 的 `unverified` 仍跳过）。bash 用 `mkdir -p out/copy && cp fixtures/fixture_launch_plan.json fixtures/fixture_retro.json fixtures/fixture_claims.json fixtures/fixture_portfolio.json out/copy/`（只复制 4 个正常夹具，不要带 `_bad`）。
- `python launch_review.py checklist --fixture out/does_not_exist.json`：退出码 2，stderr 为 `error: 夹具不存在：...`，无 JSON 输出。
- `pytest`：预期主测试通过、练习 5 skipped（`tests/test_practice.py` 每个用例开头固定 `pytest.skip("TODO n")`；填完一个 `practice.py` 函数要删掉对应 skip 再跑）。
- `ruff check .`、`ruff format --check .`、`compileall -q .`：以本机实跑为准。

## 5. 练习 TODO（`practice.py`）

5 个函数：`checklist_gaps`（清单问题列表）、`retro_action_gaps`（行动项问题列表）、`claim_gaps`（结论问题列表）、`portfolio_gaps`（作品集与项目故事问题列表）、`combine_status`（整包状态汇总）。对应 `tests/test_practice.py`：每个用例开头固定写了 `pytest.skip("TODO n")`，所以不做时 5 skipped 是预期结果；填完一个函数要删掉对应 `pytest.skip` 再跑 `pytest` 才会真正执行断言。输入输出约定见 docstring。

工程门跑完后，在 `review-record.md` 的 `## 本次运行记录` 小节写清命令、结果、未验证项与日期（可在自己的副本上填写）；`RUNS.md` 列出预期结果与待读者复跑填写的实跑列。

## 6. 边界与未验证项

- 不重讲基础册第 13/15/22/33/36/50/58/63 章同层；不展开 B9/B10/B11/B12/B13/B14 已讲内容；简历量化写法、STAR、常见追问归下一章，本方向八股与业务场景归再下一章；E5 只一句边界。
- 在线演示/可公开访问链接、真实上线、面试与招聘平台属 L3 地图，未实现、未验证，不作为 L1/L2 验收。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实平台。`RUNS.md` 与 `review-record.md` 在写作环境未执行命令，全部标“未跑/未验证”；调度方复跑后回填。
