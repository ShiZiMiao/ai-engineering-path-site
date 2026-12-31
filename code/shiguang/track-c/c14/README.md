# C14 上线、复盘与作品集：静态 JSON 夹具上的上线清单、复盘、证据链与作品集检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `LR`（上线清单项）、`RT`（复盘记录与行动项）、`EC`（证据链结论）、`PF`（作品集条目与项目故事）。每个夹具文件都带 `_notice` 字段；阈值、窗口、期限与状态是**示例参数，不是平台流程、不是招聘标准，也不是法律意见**。本目录不联网、不调用 GPU、不调用外部模型或平台 API、不需要 API key；合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 C 第 14 章（C14）《上线、复盘与作品集》的专属代码：上线清单检查（`readiness`）、上线复盘与行动项检查（`retro`）、结论/证据链检查（`evidence`）、作品集四入口与项目故事检查（`portfolio`）、四阶段汇总（`summary`）、内置断言（`check`）与写图（`figures`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号；不访问服务器。

## 1. 目录

```text
code/shiguang/track-c/c14/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── launch_review.py         # 检查与 CLI：readiness / retro / evidence / portfolio / summary / check / figures
├── main.py                  # CLI 入口，转发到 launch_review
├── make_figures.py          # 生成 2 对浅/深 SVG
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则文件（只读）
│   ├── readiness_ok.json / readiness_bad.json
│   ├── retro_ok.json / retro_bad.json
│   ├── evidence_ok.json / evidence_bad.json
│   └── portfolio_ok.json / portfolio_bad.json
├── artifacts/
│   ├── constructor_report.md  # 构造说明（报告入口）
│   ├── constructor_retro.md   # 构造说明（文章入口）
│   └── demo_notes.md          # 构造说明（演示入口）
├── tests/
│   ├── test_c14.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非运行时生成；无 `GEN_SEED` |
| 前缀 | `LR`（清单项 `item_id`）、`RT`（复盘 `retro_id` 与行动项 `action_id`）、`EC`（结论 `claim_id`）、`PF`（作品集 `entry_id`）；四入口固定 `slot` 值 `repo`/`report`/`article`/`demo` |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集；示例参数不是平台流程、招聘标准或法律意见 |
| 清单项 | `item_id`、`category`（六类：`data`/`evaluation`/`release_gate`/`rollback`/`monitoring`/`compliance`）、`check`、`owner`、`status`（`done`/`pending`/`na`）、`evidence`（工件#字段位置，多个用分号或逗号分隔）、`reason`（`na` 时必填）、`kind`（合规项为 `process_check`，用来区分流程检查项与规则判断） |
| `release` 块 | `target_checkpoint`、`previous_checkpoint`、`model_version`、`config_id`、`seed`（整数）、`window_days`（正整数）；模型/实验 checkpoint 与版本指针、训练配置与 seed 的接口位置 |
| 复盘记录 | `retro_id`、`retro_date`（ISO 日期）、`window`、`target_checkpoint`、`rollback_checkpoint`、`conclusion`、`limitation`、`next_step`、`action_items`（`action_id`、`owner`、`due`、`verification`、`status`：`open`/`in_progress`/`closed`）；`rollback_checkpoint` 不得等于 `target_checkpoint`；`due` 不早于 `retro_date`、不超过示例窗口 `due_max_days` |
| 证据链 | `claim_id`、`claim`、`evidence`（`artifact`+`locator` 列表；`locator` 只写字段或小节名、不带 `#`，两者用 `#` 拼接即“工件#字段位置”）、`limitation`、`can_say`、`cannot_say`、`status`（`supported`/`partial`/`unverified`）、`unverified_note`；`unverified` 须写 `unverified_note` 并记 `skip` |
| 作品集 | 四入口 `slot`、`path`、`run_steps`（`repo`/`demo` 必填，写本地可运行步骤或说明）、`answers_question`、`evidence`（工件#字段位置）、`project_category`（只取允许清单：P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目）；项目故事六段 + `can_say`/`cannot_say`/`unverified` |
| 过度声称词表 | `contract.json` 的 `evidence.overclaim_terms` 与 `portfolio.overclaim_terms`：已上线、稳定提升、全面领先、无需复评、保证就业、保证录用；命中记 `overclaim_term:<词>` |
| 判定规则 | 清单项 `category` 必须取自六类且六类齐全，未知类别或缺整类记 `fail`；`done` 必须有可读 `evidence` 且含字段位置，`na` 必须写 `reason` 并记 `skip`（不算通过），`pending` 不算通过；合规项若 `kind` 不是 `process_check` 记 `compliance_not_process_check`；复盘与行动项、证据链、作品集规则见上；`summary`：任一 `fail`→`fail`，含 `ok_with_skip` 且无 `fail`→`ok_with_skip`，全 `ok`→`ok` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`assumptions`、`unverified`、`fixture_note`、`not_real_launch: true`；`summary` 另有 `stages`（四阶段各自 `status`） |
| 退出码 | `ok`→0；`ok_with_skip`/`fail`→1；参数/输入/夹具/规则文件错误（缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法、日期格式非法）→stderr `error:` + 退 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 规则文件 | 脚本启动时读取 `fixtures/contract.json`（检查规则文件）：校验 `example_params`（`window_days`、`due_max_days` 为正整数示例参数）与四阶段规则段；规则文件缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本后再用 `--fixture` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实发布、面试或招聘；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是上线结论、不是面试结果、不是模型评测；不写就业承诺、薪资、公司面经或榜单；不构成法律意见 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-c/c14
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-c/c14
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。运行命令（`readiness`/`retro`/`evidence`/`portfolio`/`summary`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试与 `ruff`、只跑运行命令并标“工程门待补跑”。

## 4. 命令链与预期输出

在本目录（`code/shiguang/track-c/c14`）执行。**阶段子命令与 `summary` 的夹具参数必须显式传入，没有默认值**（`figures --out` 为可选）：四个阶段子命令必须给 `--fixture`；`summary` 必须同时给 `--readiness`、`--retro`、`--evidence`、`--portfolio` 四个夹具路径；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py readiness --fixture fixtures/readiness_ok.json
python main.py readiness --fixture fixtures/readiness_bad.json
python main.py retro --fixture fixtures/retro_ok.json
python main.py retro --fixture fixtures/retro_bad.json
python main.py evidence --fixture fixtures/evidence_ok.json
python main.py evidence --fixture fixtures/evidence_bad.json
python main.py portfolio --fixture fixtures/portfolio_ok.json
python main.py portfolio --fixture fixtures/portfolio_bad.json
python main.py summary --readiness fixtures/readiness_ok.json --retro fixtures/retro_ok.json --evidence fixtures/evidence_ok.json --portfolio fixtures/portfolio_ok.json
python main.py check
python -m pytest -q
```

预期行为（字段以本机实际输出为准，正文不预填具体读数）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `readiness --fixture fixtures/readiness_ok.json` | 六类清单各一条、`release` 块齐全 | `ok` | 0 | `passed=6`、`failed=[]`、`skipped=[]`、`not_real_launch=true` |
| `readiness --fixture fixtures/readiness_bad.json` | 缺证据、`na` 无原因、`pending`、证据缺字段位置、缺合规类、`release` 缺上一版与 seed 非法 | `fail` | 1 | `failed` 含 `done_without_evidence`、`na_without_reason`、`pending_not_closed`、`evidence_without_locator`、`missing_category_compliance`、`release_missing:previous_checkpoint`、`release_invalid_seed` |
| `retro --fixture fixtures/retro_ok.json` | 复盘三件事齐全、行动项一条 open 一条 closed 均带验证、回滚 checkpoint 与目标不同 | `ok` | 0 | `passed=1`、`failed=[]` |
| `retro --fixture fixtures/retro_bad.json` | 缺结论/限制、行动项缺 owner、closed 无验证、状态非法、回滚同目标、期限超示例窗口 | `fail` | 1 | `failed` 含 `missing_conclusion`、`missing_limitation`、`missing_owner`、`missing_verification`、`closed_without_verification`、`invalid_status`、`rollback_same_as_target`、`due_exceeds_example_window` |
| `evidence --fixture fixtures/evidence_ok.json` | 两条结论带工件/字段位置/限定 | `ok` | 0 | `passed=2`、`failed=[]` |
| `evidence --fixture fixtures/evidence_bad.json` | 缺字段位置、缺限定、过度声称、unverified 无说明、状态非法、重复 ID | `fail` | 1 | `failed` 含 `missing_artifact_or_locator`、`missing_limitation`、`overclaim_term`、`unverified_without_note`、`invalid_status`、`duplicate_claim_id` |
| `portfolio --fixture fixtures/portfolio_ok.json` | 四入口齐全、本地运行步骤、六段故事与边界 | `ok` | 0 | `passed=5`、`failed=[]`、条目 `project_category` 取自允许清单 |
| `portfolio --fixture fixtures/portfolio_bad.json` | 缺入口、未知 slot、缺路径、缺本地运行步骤、项目类别越界、过度声称、缺取舍 | `fail` | 1 | `failed` 含 `missing_slot`、`unknown_slot`、`missing_path`、`missing_local_run_steps`、`project_category_not_allowed`、`overclaim_term`、`missing_approach_tradeoff` |
| `summary --readiness ... --retro ... --evidence ... --portfolio ...` | 四个正常夹具 | `ok` | 0 | `stages` 四项均 `ok`、`passed=14` |
| `summary` 含任一缺陷夹具 | — | `fail` | 1 | `stages` 对应阶段为 `fail` |
| `check` | 内置断言 | — | 0 | `check: ok（5 组断言通过）` |

**统一口径**：各数据子命令输出 JSON 到 stdout，均含 `stage`、`status`、`passed`、`failed`、`skipped`、`assumptions`、`unverified`、`fixture_note`、`not_real_launch: true`。`ok_with_skip` 与 `fail` 都退 1，`skip` 不算通过；`check` 只打印纯文本。`out/` 副本规则：要改夹具做对照实验时，先建 `out/` 目录，把 `fixtures/` 里的夹具复制到 `out/` 再改副本运行，**不要改 `fixtures/` 源**（PowerShell：`New-Item -ItemType Directory -Force out`、`Copy-Item fixtures/readiness_ok.json out/readiness_ok_copy.json`；bash：`mkdir -p out`、`cp fixtures/readiness_ok.json out/readiness_ok_copy.json`）。

## 5. 各子命令字段

- **`readiness`**：六类清单项 + `release` 块检查。清单项的 `category` 必须取自规则文件 `contract.json` 六类且六类都出现；`done` 必须有可读 `evidence` 且含“工件#字段位置”；`pending` 记 `pending_not_closed`；`na` 写 `reason` 记 `skip`，不写原因记 `na_without_reason`。`release` 缺字段记 `release_missing:<字段>`，`seed` 非整数记 `release_invalid_seed`，`window_days` 非正整数记 `release_invalid_window_days`。合规项 `kind` 必须是 `process_check`，否则记 `compliance_not_process_check`（合规台账只写流程与检查项，不构成法律意见）。
- **`retro`**：复盘记录 `retro_id` 与 `retro_date` 必填且日期为 ISO；`conclusion`、`limitation`、`next_step` 必填；`rollback_checkpoint` 不得等于 `target_checkpoint`；行动项 `action_id` 以 `RT` 开头，须有 `owner`、`due`、`verification`、`status`（缺项记 `missing_<字段>`，如 `missing_verification`）；`status` 为 `closed` 时缺验证记 `closed_without_verification`；`due` 早于复盘日记 `due_before_retro_date`，超出示例窗口记 `due_exceeds_example_window`。
- **`evidence`**：每条结论 `claim_id` 以 `EC` 开头且不重复；`claim`、`limitation`、`can_say`、`cannot_say` 必填；`evidence` 是非空列表，每项要有 `artifact` 与 `locator`；`status` 取 `supported`/`partial`/`unverified`，`unverified` 须写 `unverified_note` 并记 `skip`；`claim` 或 `can_say` 命中规则文件里的过度声称词记 `overclaim_term:<词>`。
- **`portfolio`**：四入口 `repo`/`report`/`article`/`demo` 必须齐全、无重复、无未知 `slot`；每条有 `path`、`answers_question`、`evidence`（含字段位置）；`repo` 与 `demo` 必须有 `run_steps`（本地可运行步骤或说明）；`project_category` 若填写必须在规则文件允许的四个项目类别内；`run_steps`、`answers_question` 与项目故事六段、`can_say` 命中过度声称词记 `overclaim_term:<词>`；项目故事六段与 `can_say`、`cannot_say`、`unverified` 必填。`artifacts/` 下有三份构造说明（`constructor_report.md`、`constructor_retro.md`、`demo_notes.md`），对应正常夹具的报告、文章与演示入口路径。
- **`summary`**：四个阶段各自跑一遍；任一 `fail`→`fail`；含 `ok_with_skip` 且无 `fail`→`ok_with_skip`；全 `ok`→`ok`。
- **`check`**：内置 5 组断言（readiness 正常/跳过/缺陷/合规 kind、retro 正常/缺陷、evidence 正常/跳过/过度声称/缺陷、portfolio 正常/缺陷、summary 合并规则）；通过退 0，失败退 1，参数/夹具结构错误退 2。
- **`figures`**：调用 `make_figures.py` 生成 2 对浅/深 SVG，默认写到 `book/track-c/assets/images/c14/`，可用 `--out` 改输出目录。

## 6. 工程门

在 `c14` 目录执行（`pytest`/`ruff` 首次安装需联网一次；离线环境先跑运行命令并标“工程门待补跑”）：

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_c14.py` 是软件测试（验证函数与命令行行为），不是模型评测、不是上线结论、不是招聘结论；`tests/test_practice.py` 仅放练习断言，`practice.py` 未实现时自动 skip（5 个 TODO 非必做，实现后跑 `python -m pytest -q tests/test_practice.py` 断言通过即算完成，不影响必做与工程门）。

## 7. 未验证

- 真实模型上线、真实实验追踪与模型注册、代码托管、静态站点与演示托管、在线评测与招聘平台均未验证（只作正文 L3 地图）；
- `check`/`pytest`/`ruff`/`compileall`/`figures`/`quarto render` 的实际输出以本机运行为准，正文不预填读数；
- macOS/Linux、远端 CI、干净环境重装未验证；
- 未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包；
- 合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论。
