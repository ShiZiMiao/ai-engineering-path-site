# C16 面试：本方向八股与业务场景：静态 JSON 夹具上的概念追问、业务场景与领域表达检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不用于业务读数；不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `TQ`（本方向核心概念追问）、`SC`（业务场景题）、`AN`（领域表达与模拟回答），独立构造，不复用 C14/C15 或 A21/B17 的夹具。每个夹具文件都带 `_notice` 字段；`max_answer_seconds` 是**示例参数，不是面试评分标准、不是招聘标准、不是公司流程**。本目录不联网、不调用 GPU、不调用外部模型或面试/招聘/ATS 平台 API、不需要 API key、不访问服务器。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 C 第 16 章（C16）《面试：本方向八股与业务场景》的专属代码：本方向核心概念追问检查（`concepts`）、业务场景题检查（`scenarios`）、领域表达与模拟回答检查（`expression`）、三阶段汇总（`summary`）、内置断言（`check`）与写图（`figures`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号；不访问服务器。

## 1. 目录

```text
code/shiguang/track-c/c16/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── interview_c.py           # 检查与 CLI：concepts / scenarios / expression / summary / check / figures
├── main.py                  # CLI 入口，转发到 interview_c
├── make_figures.py          # 生成 2 对浅/深 SVG
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则文件（只读）
│   ├── concepts_ok.json / concepts_bad.json
│   ├── scenarios_ok.json / scenarios_bad.json
│   └── expression_ok.json / expression_bad.json
├── tests/
│   ├── test_c16.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
├── review-record.md
└── _count.py              # 临时字数统计辅助（不属于交付物、不被正文/测试引用，可删除）
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非题库、非运行时生成；无 `GEN_SEED` |
| 前缀 | `TQ`（概念追问 `question_id`）、`SC`（业务场景 `scenario_id`）、`AN`（领域表达 `answer_id`）；独立构造，不引用 `track-a/a21`、`track-b/b17` 或 `track-c/c15` 的夹具 |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集、不是题库、不是公司面经，不进入案例圣经；示例参数不是面试评分标准、不是招聘标准、不是公司流程 |
| 概念追问 | `question_id`（`TQ` 前缀）、`topic`（七类之一）、`question`、`one_line_conclusion`、`mechanism_example`、`training_landing`、`pitfall`、`boundary`、`source_ref`、`status`（`answered`/`unverified`）、`unverified_note` |
| 业务场景题 | `scenario_id`（`SC` 前缀）、`scenario_type`（六类之一）、`goal`、`constraints`、`metric_definition`、`baseline`、`data_split`、`plan`、`evaluation`、`guardrail`、`risks`、`boundary`、`status`、`unverified_note` |
| 领域表达 | `answer_id`（`AN` 前缀）、`ref`（`TQ…` 或 `SC…`，前缀校验；`ref` 是否存在默认单阶段不判 `fail`）、`steps`（`clarify`/`conclusion`/`mechanism`/`training_landing`/`evidence`/`boundary`，至少 4 步且含 `conclusion`/`mechanism`/`boundary`）、`conclusion`、`mechanism_or_evidence`、`source_ref`、`limitation`、`unverified`、`status`、`unverified_note` |
| 判定规则 | 条目缺必填字段记 `missing_<字段>`；`topic` 不在七类记 `invalid_topic`；`scenario_type` 不在六类记 `invalid_scenario_type`；`steps` 少记 `too_few_steps`、未知步骤记 `unknown_step:<步骤>`、缺必需步骤记 `missing_required_step:<步骤>`；`ref` 非 `TQ`/`SC` 开头记 `invalid_ref`；过度声称词表命中记 `overclaim_marker:<词>`；红线词表命中记 `redline_marker:<词>`；`unverified` 缺 `unverified_note` 记 `unverified_without_note` 并 `fail`，有说明记 `skip`；`status` 非法记 `invalid_status`；`summary`：任一 `fail`→`fail`，含 `skip` 且无 `fail`→`ok_with_skip`，全 `ok`→`ok` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`assumptions`、`unverified`、`fixture_note`、`not_real_interview: true`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 退出码 | `ok`→0；`ok_with_skip`/`fail`→1；参数/输入/夹具/规则文件错误（缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法）→stderr `error:` + 退 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 规则文件 | 脚本启动时读取 `fixtures/contract.json`：校验 `example_params.max_answer_seconds`（正整数示例参数）与三段规则；规则文件缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本后再用 `--fixture` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实面试、招聘、ATS 或录用；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是模型评测、面试结果、招聘结论或录用结论；不写就业承诺、薪资、公司面经或榜单 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-c/c16
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-c/c16
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。运行命令（`concepts`/`scenarios`/`expression`/`summary`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试与 `ruff`、只跑运行命令并标“工程门待补跑”。

## 4. 命令链与预期输出

在本目录（`code/shiguang/track-c/c16`）执行。**阶段子命令与 `summary` 的夹具参数必须显式传入，没有默认值**（`figures --out` 为可选）：阶段子命令必须给 `--fixture`；`summary` 必须同时给 `--concepts`、`--scenarios`、`--expression` 三个夹具路径；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py concepts --fixture fixtures/concepts_ok.json
python main.py concepts --fixture fixtures/concepts_bad.json
python main.py scenarios --fixture fixtures/scenarios_ok.json
python main.py scenarios --fixture fixtures/scenarios_bad.json
python main.py expression --fixture fixtures/expression_ok.json
python main.py expression --fixture fixtures/expression_bad.json
python main.py summary --concepts fixtures/concepts_ok.json --scenarios fixtures/scenarios_ok.json --expression fixtures/expression_ok.json
python main.py check
python -m pytest -q
```

预期行为（字段以本机实际输出为准，正文不预填具体读数）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `concepts --fixture fixtures/concepts_ok.json` | 七条覆盖七类问题域、五段齐全、`source_ref` 指回 C 章 | `ok` | 0 | `passed=7`、`failed=[]`、`not_real_interview=true` |
| `concepts --fixture fixtures/concepts_bad.json` | 问题域未知、缺段、缺来源回链、过度声称、未验证无说明、状态非法、前缀错 | `fail` | 1 | `failed` 含 `invalid_topic`、`missing_one_line_conclusion`、`missing_mechanism_example`、`missing_source_ref`、`overclaim_marker`、`unverified_without_note`、`invalid_status`、`prefix_not_TQ` |
| `scenarios --fixture fixtures/scenarios_ok.json` | 六条覆盖六类场景、七步字段齐全 | `ok` | 0 | `passed=6`、`failed=[]` |
| `scenarios --fixture fixtures/scenarios_bad.json` | 场景类型未知、缺目标/约束/口径/基线/护栏/边界、过度声称、未验证无说明、状态非法 | `fail` | 1 | `failed` 含 `invalid_scenario_type`、`missing_goal`、`missing_constraints`、`missing_metric_definition`、`missing_baseline`、`missing_guardrail`、`missing_boundary`、`overclaim_marker`、`unverified_without_note`、`invalid_status` |
| `expression --fixture fixtures/expression_ok.json` | 五条引用、步骤与限定齐全 | `ok` | 0 | `passed=5`、`failed=[]` |
| `expression --fixture fixtures/expression_bad.json` | 缺 ref、步骤不足/未知/缺必需步骤、红线词、过度声称、缺结论/限定、未验证无说明、状态非法 | `fail` | 1 | `failed` 含 `missing_ref`、`too_few_steps`、`unknown_step`、`missing_required_step`、`redline_marker`、`overclaim_marker`、`missing_conclusion`、`missing_limitation`、`unverified_without_note`、`invalid_status` |
| `summary --concepts ... --scenarios ... --expression ...` | 三个正常夹具 | `ok` | 0 | `stages` 三项均 `ok`、`passed=18` |
| `summary` 含任一缺陷夹具 | — | `fail` | 1 | `stages` 对应阶段为 `fail` |
| `check` | 内置断言 | — | 0 | `check: ok（5 组断言通过）` |

**统一口径**：各数据子命令输出 JSON 到 stdout，均含 `stage`、`status`、`passed`、`failed`、`skipped`、`assumptions`、`unverified`、`fixture_note`、`not_real_interview: true`。`ok_with_skip` 与 `fail` 都退 1，`skip` 不算通过；`check` 只打印纯文本。`out/` 副本规则：要改夹具做对照实验时，先建 `out/` 目录，把 `fixtures/` 里的夹具复制到 `out/` 再改副本运行，**不要改 `fixtures/` 源**（PowerShell：`New-Item -ItemType Directory -Force out`、`Copy-Item fixtures/concepts_ok.json out/concepts_ok_copy.json`；bash：`mkdir -p out`、`cp fixtures/concepts_ok.json out/concepts_ok_copy.json`）。

## 5. 各子命令字段

- **`concepts`**：条目 `question_id` 以 `TQ` 开头且不重复；必填 `topic`、`question`、`one_line_conclusion`、`mechanism_example`、`training_landing`、`pitfall`、`boundary`、`source_ref`、`status`；`topic` 取七类编码之一；六段文本命中过度声称词记 `overclaim_marker:<词>`；`status` 取 `answered`/`unverified`，`unverified` 须写 `unverified_note` 并记 `skip`。
- **`scenarios`**：条目 `scenario_id` 以 `SC` 开头且不重复；必填 `scenario_type`、`goal`、`constraints`、`metric_definition`、`baseline`、`data_split`、`plan`、`evaluation`、`guardrail`、`risks`、`boundary`、`status`；`scenario_type` 取六类编码之一；过度声称与 `unverified` 规则同上。
- **`expression`**：条目 `answer_id` 以 `AN` 开头且不重复；必填 `ref`、`steps`、`conclusion`、`mechanism_or_evidence`、`source_ref`、`limitation`、`unverified`、`status`；`ref` 须以 `TQ` 或 `SC` 开头；`steps` 至少 4 步、步骤枚举合法且含 `conclusion`/`mechanism`/`boundary`；`conclusion` 等字段命中红线词记 `redline_marker:<词>`，否则查过度声称词记 `overclaim_marker:<词>`；`unverified` 须写说明并记 `skip`。
- **`summary`**：三阶段各自跑一遍；任一 `fail`→`fail`；含 `ok_with_skip` 且无 `fail`→`ok_with_skip`；全 `ok`→`ok`。
- **`check`**：内置 5 组断言（concepts 正常/跳过/缺陷、scenarios 正常/跳过/缺陷、expression 正常/跳过/缺陷、summary 合并规则、规则文件与夹具声明）；通过退 0，失败退 1，参数/夹具结构错误退 2。
- **`figures`**：调用 `make_figures.py` 生成 2 对浅/深 SVG，默认写到 `book/track-c/assets/images/c16/`，可用 `--out` 改输出目录。

## 6. 工程门

在 `c16` 目录执行（`pytest`/`ruff` 首次安装需联网一次；离线环境先跑运行命令并标“工程门待补跑”）：

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_c16.py` 是软件测试（验证函数与命令行行为），不是模型评测、不是面试结果、不是招聘结论或录用结论；`tests/test_practice.py` 仅放练习断言，`practice.py` 未实现时自动 skip（5 个 TODO 非必做，实现后跑 `python -m pytest -q tests/test_practice.py` 断言通过即算完成，不影响必做与工程门）。

## 7. 未验证

- 真实面试环节、在线笔试/在线评测、远程面试环境、录用沟通与 ATS 均未验证（只作正文 L3 地图）；
- `check`/`pytest`/`ruff`/`compileall`/`figures`/`quarto render` 的实际输出以本机运行为准，正文不预填读数；
- macOS/Linux、远端 CI、干净环境重装未验证；
- 未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包；
- 合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论。
