# A21 面试：本方向八股与业务场景：静态 JSON 夹具上的概念追问、业务场景与表达检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `CQ`（概念追问）、`SQ`（业务场景）、`EQ`（表达与模拟回答）；独立构造，不 import、不复制、不引用上一章 `code/shiguang/track-a/a20/` 的 `RB`/`ST`/`FQ` 夹具，也不引用 `code/shiguang/track-b/b17/` 任何文件。每个夹具文件都带 `_notice` 字段；时间窗、阈值、状态是**示例参数，不是面试评分标准、不是招聘标准、不是公司流程**。本目录不联网、不调用招聘/面试/ATS 平台 API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 A 第 21 章（A21）《面试：本方向八股与业务场景》的专属代码：本方向核心概念追问检查（`concepts`）、业务场景题检查（`scenarios`）、表达与模拟回答检查（`expression`）、三阶段汇总（`summary`）、离线自检（`check`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-a/a21/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── interview_a.py           # 检查函数与 CLI：concepts / scenarios / expression / summary
├── main.py                  # 本地 CLI 入口（含 check 自检）
├── practice.py              # 5 个练习 TODO；不做时自动 skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── concepts_ok.json / concepts_bad.json
│   ├── scenarios_ok.json / scenarios_bad.json
│   └── expression_ok.json / expression_bad.json
├── tests/
│   ├── test_a21.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
├── DATA_CARD.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非题库、非运行时生成；无 `GEN_SEED` |
| 前缀 | `CQ`（概念追问 `question_id`）、`SQ`（业务场景 `scenario_id`）、`EQ`（表达与模拟回答 `answer_id`）；独立构造，不引用 `track-b/b17` 或 `a20` 的夹具 |
| 声明的字段 | 每个夹具文件都有 `_notice`：静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，不进入案例圣经；示例参数不是面试评分标准、不是招聘标准、不是公司流程 |
| 夹具结构 | 概念：`question_id`、`topic`（七类之一）、`question`、`one_line_conclusion`、`mechanism`、`business_landing`、`pitfall`、`boundary`、`source_ref`、`status`（`answered`/`partial`/`unverified`）、`unverified_note`；场景：`scenario_id`、`scenario_type`（六类之一）、`goal`、`constraints`、`metric_definition`、`baseline`、`data_label`、`plan`、`evaluation`、`guardrail`、`risks`、`boundary`、`status`、`unverified_note`；表达：`answer_id`、`ref`（指向 `CQ…`/`SQ…`）、`steps`（`clarify`/`conclusion`/`mechanism`/`business_landing`/`boundary`，至少 4 步且含 `conclusion`/`mechanism`/`boundary`）、`conclusion`、`evidence_or_mechanism`、`source_ref`、`limitation`、`unverified`、`status`、`unverified_note` |
| 判定规则 | 概念：必填字段齐全、`topic` 合法、无过度声称词 → 通过；缺字段/topic 未知/过度声称/`unverified` 缺说明 → `fail`；`unverified` 有说明记 `skip`。场景：同理，`scenario_type` 合法。表达：必填字段齐全、`steps` 合法且覆盖必需步骤、无红线词/过度声称词 → 通过；缺字段/`ref` 缺失/`steps` 不足或未知/红线词/过度声称/`unverified` 缺说明 → `fail`；`ref` 是否存在不在单阶段强制。`summary`：任一 `fail`→`fail`；含 `ok_with_skip`/`skip` 且无 `fail`→`ok_with_skip`；全 `ok`→`ok` |
| 阶段 `status` 四值 | `ok`（全部通过）、`ok_with_skip`（有通过也有跳过）、`skip`（全部跳过）、`fail`（有失败项）；与条目自身的 `status`（`answered`/`partial`/`unverified`）分开，不要混用 |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `example_params.max_answer_seconds`（正整数的示例参数）、`concepts`/`scenarios`/`expression` 三段、`allowed_steps` 与 `required_steps` 子集关系、`min_steps`；契约缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实面试、招聘、ATS 或录用流程；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是模型评测、面试结果、招聘结论或录用结论；不写就业承诺、薪资、公司面经；不 import 或重跑 A1–A20，不引用 `track-b/b17` |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-a/a21
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-a/a21
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`interview_a.py` 与 `main.py` 五个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-a/a21` 目录执行：

```powershell
cd code/shiguang/track-a/a21
python main.py concepts
python main.py scenarios
python main.py expression
python main.py summary
echo $LASTEXITCODE
python main.py concepts --fixture fixtures/concepts_bad.json
python main.py concepts --fixture out/does_not_exist.json
python main.py summary --out out/summary.json
python main.py check
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `concepts`：退出码 1，`status="ok_with_skip"`，`passed=2`（`CQ0001`、`CQ0002` 为 `answered`），`skipped` 含 `CQ0003`（`unverified`，原因取 `unverified_note`），`failed=[]`。`ok_with_skip` 不是全通过。
- `scenarios`：退出码 0，`status="ok"`，`passed=2`，`failed=[]`。
- `expression`：退出码 1，`status="ok_with_skip"`，`passed=2`，`skipped` 含 `EQ0003`（`unverified`）。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"concepts":"ok_with_skip","scenarios":"ok","expression":"ok_with_skip"}`。
- 缺陷夹具 `concepts --fixture fixtures/concepts_bad.json`：退出码 1，`status="fail"`，`failed` 含 `CQ9001`（`invalid_topic`、`missing_one_line_conclusion`、`missing_mechanism`、`missing_source_ref` 等）、`CQ9002`（`overclaim_marker`）、`CQ9003`（`unverified_without_note`）；`scenarios_bad` 含 `invalid_scenario_type`、`missing_goal`、`missing_guardrail`、`overclaim_marker`、`unverified_without_note`；`expression_bad` 含 `missing_ref`、`too_few_steps`、`unknown_step`、`redline_marker`、`unverified_without_note`，`EQ9003` 的 `ref` 指向不存在的条目但默认单阶段不报 `ref_not_found`。
- 参数/输入/夹具错误：stderr 输出 `error:`，退出码 2，不输出 JSON。
- `python main.py check`：逐项 `[PASS]`/`[FAIL]`，最后 `check 汇总：9/9 通过`，退出码 0；这不是模型评测、面试结果、招聘结论或录用结论。
- `python -m pytest -q`：`practice.py` 5 个 TODO 未实现时 `tests/test_practice.py` 5 条 `skipped` 属正常，不是环境问题。

副本先红后绿（不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\concepts_ok.json, fixtures\scenarios_ok.json, fixtures\expression_ok.json, fixtures\contract.json out\copy\
python main.py summary --fixtures out/copy
# 用编辑器把 out\copy\concepts_ok.json 中 CQ0001 的 one_line_conclusion 改为空字符串后：
python main.py concepts --fixtures out/copy
# 预期：status="fail"、failed 含 missing_one_line_conclusion、退出码 1
```

说明：`main.py` 的检查规则始终读仓库内 `fixtures/contract.json`（`--fixtures` 只改夹具目录，不改契约路径）；复制 `contract.json` 进 `out/copy/` 只是让副本目录与 `fixtures/` 同构、便于以后改副本规则而不污染源，不参与本次先红后绿判定。

bash：

```bash
mkdir -p out/copy
cp fixtures/concepts_ok.json fixtures/scenarios_ok.json fixtures/expression_ok.json fixtures/contract.json out/copy/
python main.py summary --fixtures out/copy
```

## 5. 练习

`practice.py` 有 5 个 TODO：`concept_gaps`、`scenario_gaps`、`expression_gaps`、`align_answers`、`combine_status`，约定见 docstring（与 `interview_a.py` 同源）；未实现时 `tests/test_practice.py` 5 条断言自动 `skipped`，属正常，不是环境问题；实现后按 docstring 校验。

## 6. 数据与边界提示

- `fixtures/` 全部是**静态 JSON 测试夹具**，不是数据集、不是题库、不是公司面经，不进入案例圣经；时间窗、状态与示例参数不是面试评分标准或公司流程。
- 夹具示例用独立构造项目名与通用构造业务背景（知识库问答、成本延迟、安全护栏等），不挂到发布助手、工单 Agent 等已命名项目上，不出现平台/公司名、面经原文、薪资或内推。
- 真实面试环节、在线评测与 ATS 属章末 L3 地图，**未验证**；本目录不代替 A20 的简历与 STAR 检查，不重讲 A1–A20 的实现。
