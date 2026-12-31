# C15 简历与项目讲述：静态 JSON 夹具上的简历条目、STAR 与常见追问检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `CR`（简历项目条目）、`CS`（STAR 讲述）、`CF`（常见追问与证据对齐）。每个夹具文件都带 `_notice` 字段；阈值、时间窗与状态是**示例参数，不是招聘标准、不是公司流程，也不是面试或录用结论**。本目录不联网、不调用 GPU、不调用外部模型或招聘/面试/ATS 平台 API、不需要 API key、不访问服务器。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 C 第 15 章（C15）《简历与项目讲述》的专属代码：简历项目条目与量化四件套检查（`bullets`）、STAR 项目讲述检查（`star`）、常见追问与证据对齐检查（`followups`）、三阶段汇总（`summary`）、内置断言（`check`）与写图（`figures`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号；不访问服务器。

## 1. 目录

```text
code/shiguang/track-c/c15/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── resume_checks.py         # 检查与 CLI：bullets / star / followups / summary / check / figures
├── main.py                  # CLI 入口，转发到 resume_checks
├── make_figures.py          # 生成 2 对浅/深 SVG
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则文件（只读）
│   ├── resume_ok.json / resume_bad.json
│   ├── star_ok.json / star_bad.json
│   └── followups_ok.json / followups_bad.json
├── artifacts/               # 构造示例工件文件（只读，供证据位置引用）
│   ├── eval_report.md
│   ├── eval_protocol.md
│   ├── benchmark_report.md
│   ├── repro_record.md
│   ├── train_config.md
│   ├── launch_record.md
│   └── compliance_register.md
├── tests/
│   ├── test_c15.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非运行时生成；无 `GEN_SEED` |
| 前缀 | `CR`（简历项目条目 `bullet_id`）、`CS`（STAR 讲述 `star_id`）、`CF`（常见追问 `followup_id`）；独立构造，不复用其他章夹具，不新建共享夹具 |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集；示例参数不是招聘标准、公司流程或面试结论 |
| 简历项目条目 | `bullet_id`、`project`、`role`、`scope`、`action`、`result`、`baseline`、`metric_definition`、`window`、`evidence`（`artifact`+`locator` 列表）、`limitation`、`role_basis`（`independent`/`on_existing_baseline`/`reproduced`）、`compute_prereq`、`repro_level`（`bitwise`/`statistical`/`trend`/`conclusion_only`）、`status`（`verified`/`unverified`）、`unverified_note`；四件套必填；区间/样本量不设字段，只写在 `result` 或 `limitation` 自由文本，不因缺区间判 `fail` |
| STAR 讲述 | `star_id`、`project_ref`、`situation`、`task`、`action`、`result`、`limitation`、`role`、`evidence`、`can_say`、`cannot_say`、`unverified`、`short_conclusion`、`long_conclusion`、`short_version_consistent`、`status`、`unverified_note`；S/T/A/R 四段必填；`short_conclusion` 与 `long_conclusion` 须一致；不出现 `learning` 字段，校验不查 Learning |
| 常见追问 | `followup_id`、`bullet_ref`（条目 ID，`CR` 开头）、`category`（九类编码）、`question`、`answer`、`evidence`、`limitation`、`status`（`answered`/`partial`/`unverified`）、`unverified_note` |
| 过度声称词表 | `contract.json` 三段共用：已上线、稳定提升、全面领先、无需复评、保证就业、保证录用、完全复现、真实模型效果、上线系统；命中记 `overclaim_term:<词>` |
| 判定规则 | 条目缺必填字段记 `missing_<字段>`；证据非空但缺 `artifact`/`locator` 记 `missing_artifact_or_locator`；`role` 命中 `独立搭建团队`/`独立完成团队`/`负责整个项目` 记 `role_overclaim`；`unverified` 缺 `unverified_note` 记 `unverified_without_note` 并 `fail`，有说明记 `skip`；状态非法记 `invalid_status`；STAR 缺 `task` 等记 `missing_<字段>`，两版结论不一致记 `short_version_mismatch`；追问类别不在九类记 `invalid_category`，`bullet_ref` 非 `CR` 开头记 `invalid_bullet_ref`；`summary`：任一 `fail`→`fail`，含 `skip` 且无 `fail`→`ok_with_skip`，全 `ok`→`ok` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`assumptions`、`unverified`、`fixture_note`、`not_real_hiring: true`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 退出码 | `ok`→0；`ok_with_skip`/`fail`→1；参数/输入/夹具/规则文件错误（缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法）→stderr `error:` + 退 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 规则文件 | 脚本启动时读取 `fixtures/contract.json`（检查规则文件）：校验 `example_params`（`window_days`、`star_minutes`、`short_version_minutes` 为正整数示例参数）与三段规则；规则文件缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本后再用 `--fixture` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实投递、面试、ATS 或招聘；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是模型评测、招聘结论、面试结果或录用结论；不写就业承诺、薪资、公司面经或榜单 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-c/c15
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-c/c15
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。运行命令（`bullets`/`star`/`followups`/`summary`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试与 `ruff`、只跑运行命令并标“工程门待补跑”。

## 4. 命令链与预期输出

在本目录（`code/shiguang/track-c/c15`）执行。**阶段子命令与 `summary` 的夹具参数必须显式传入，没有默认值**（`figures --out` 为可选）：阶段子命令必须给 `--fixture`；`summary` 必须同时给 `--resume`、`--star`、`--followups` 三个夹具路径；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py bullets --fixture fixtures/resume_ok.json
python main.py bullets --fixture fixtures/resume_bad.json
python main.py star --fixture fixtures/star_ok.json
python main.py star --fixture fixtures/star_bad.json
python main.py followups --fixture fixtures/followups_ok.json
python main.py followups --fixture fixtures/followups_bad.json
python main.py summary --resume fixtures/resume_ok.json --star fixtures/star_ok.json --followups fixtures/followups_ok.json
python main.py check
python -m pytest -q
```

预期行为（字段以本机实际输出为准，正文不预填具体读数）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `bullets --fixture fixtures/resume_ok.json` | 三条条目四件套齐全 | `ok` | 0 | `passed=3`、`failed=[]`、`not_real_hiring=true` |
| `bullets --fixture fixtures/resume_bad.json` | 缺基线/口径/时间窗/证据、证据缺字段位置、角色夸大、过度声称、未验证无说明、状态非法 | `fail` | 1 | `failed` 含 `missing_baseline`、`missing_metric_definition`、`missing_window`、`missing_evidence`、`missing_artifact_or_locator`、`role_overclaim`、`overclaim_term`、`unverified_without_note`、`invalid_status` |
| `star --fixture fixtures/star_ok.json` | 四段齐全、两版结论一致 | `ok` | 0 | `passed=1`、`failed=[]` |
| `star --fixture fixtures/star_bad.json` | 缺 T/限定、缺证据、证据缺字段位置、两版冲突、角色夸大、过度声称、未验证无说明 | `fail` | 1 | `failed` 含 `missing_task`、`missing_limitation`、`missing_evidence`、`missing_artifact_or_locator`、`short_version_mismatch`、`role_overclaim`、`overclaim_term`、`unverified_without_note` |
| `followups --fixture fixtures/followups_ok.json` | 九类各 1 条 | `ok` | 0 | `passed=9`、`failed=[]` |
| `followups --fixture fixtures/followups_bad.json` | 类别未知、条目引用错、缺问题/回答/限定、证据缺字段位置、过度声称、未验证无说明、状态非法 | `fail` | 1 | `failed` 含 `invalid_category`、`invalid_bullet_ref`、`missing_question`、`missing_answer`、`missing_limitation`、`missing_artifact_or_locator`、`overclaim_term`、`unverified_without_note`、`invalid_status` |
| `summary --resume ... --star ... --followups ...` | 三个正常夹具 | `ok` | 0 | `stages` 三项均 `ok`、`passed=13` |
| `summary` 含任一缺陷夹具 | — | `fail` | 1 | `stages` 对应阶段为 `fail` |
| `check` | 内置断言 | — | 0 | `check: ok（5 组断言通过）` |

**统一口径**：各数据子命令输出 JSON 到 stdout，均含 `stage`、`status`、`passed`、`failed`、`skipped`、`assumptions`、`unverified`、`fixture_note`、`not_real_hiring: true`。`ok_with_skip` 与 `fail` 都退 1，`skip` 不算通过；`check` 只打印纯文本。`out/` 副本规则：要改夹具做对照实验时，先建 `out/` 目录，把 `fixtures/` 里的夹具复制到 `out/` 再改副本运行，**不要改 `fixtures/` 源**（PowerShell：`New-Item -ItemType Directory -Force out`、`Copy-Item fixtures/resume_ok.json out/resume_ok_copy.json`；bash：`mkdir -p out`、`cp fixtures/resume_ok.json out/resume_ok_copy.json`）。

## 5. 各子命令字段

- **`bullets`**：条目 `bullet_id` 以 `CR` 开头且不重复；必填 `project`、`role`、`scope`、`action`、`result`、`baseline`、`metric_definition`、`window`、`evidence`、`limitation`；`evidence` 为非空列表且每项有 `artifact` 与 `locator`；`role_basis` 若填须在三种句式内；`repro_level` 若填须在四级内；`role` 命中夸大词记 `role_overclaim`；`project`/`action`/`result`/`scope`/`limitation` 命中过度声称词记 `overclaim_term:<词>`；`status` 取 `verified`/`unverified`，`unverified` 须写 `unverified_note` 并记 `skip`。
- **`star`**：`star_id` 以 `CS` 开头且不重复；必填 `project_ref`、`situation`、`task`、`action`、`result`、`limitation`、`role`、`can_say`、`cannot_say`、`unverified`、`short_conclusion`、`long_conclusion`；`evidence` 规则同上；`short_version_consistent` 必须为 `true` 且 `short_conclusion` 与 `long_conclusion` 文本一致，否则记 `short_version_mismatch`；不检查 `learning`。
- **`followups`**：`followup_id` 以 `CF` 开头且不重复；必填 `bullet_ref`、`category`、`question`、`answer`、`evidence`、`limitation`、`status`；`bullet_ref` 须以 `CR` 开头；`category` 须为九类编码之一；`status` 取 `answered`/`partial`/`unverified`，`unverified` 须写 `unverified_note` 并记 `skip`。
- **`summary`**：三阶段各自跑一遍；任一 `fail`→`fail`；含 `ok_with_skip` 且无 `fail`→`ok_with_skip`；全 `ok`→`ok`。
- **`check`**：内置 5 组断言（bullets 正常/跳过/缺陷、star 正常/Learning 不检查/两版冲突/缺陷、followups 正常/跳过/缺陷、summary 合并规则、规则文件与夹具声明）；通过退 0，失败退 1，参数/夹具结构错误退 2。
- **`figures`**：调用 `make_figures.py` 生成 2 对浅/深 SVG，默认写到 `book/track-c/assets/images/c15/`，可用 `--out` 改输出目录。

## 6. 工程门

在 `c15` 目录执行（`pytest`/`ruff` 首次安装需联网一次；离线环境先跑运行命令并标“工程门待补跑”）：

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_c15.py` 是软件测试（验证函数与命令行行为），不是模型评测、不是招聘结论、不是面试结果或录用结论；`tests/test_practice.py` 仅放练习断言，`practice.py` 未实现时自动 skip（5 个 TODO 非必做，实现后跑 `python -m pytest -q tests/test_practice.py` 断言通过即算完成，不影响必做与工程门）。

## 7. 未验证

- 真实简历筛选/ATS 解析、在线投递与申请跟踪、笔试/在线评测、面试流程与录用流程均未验证（只作正文 L3 地图）；
- `check`/`pytest`/`ruff`/`compileall`/`figures`/`quarto render` 的实际输出以本机运行为准，正文不预填读数；
- macOS/Linux、远端 CI、干净环境重装未验证；
- 未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包；
- 合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论。
