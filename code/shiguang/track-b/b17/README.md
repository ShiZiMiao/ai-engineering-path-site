# B17 面试：本方向八股与业务场景（`b17` 面试准备检查）

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集/不是题库/不是公司面经**。夹具静态、只读、无 `GEN_SEED`（随机生成夹具用的种子）、不在运行时生成；前缀固定为 `IQ`（本方向核心概念追问）、`BS`（业务场景题）、`EX`（表达与模拟回答），独立构造，不复用上一章的 `RB`/`ST`/`QA` 夹具。每个夹具文件都带 `_notice` 字段；阈值、时长、状态是**示例参数，不是面试评分标准、不是招聘标准、不是公司流程**。本目录不联网、不调用面试/招聘/ATS 平台 API 或外部 LLM API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 B 第 17 章（B17）《面试：本方向八股与业务场景》的专属代码：本方向核心概念追问检查（`concepts`）、业务场景题检查（`scenarios`）、表达与模拟回答检查（`expression`）、三阶段汇总（`summary`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-b/b17/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── interview_prep.py        # CLI：concepts / scenarios / expression / summary
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── fixture_concepts.json / _bad.json
│   ├── fixture_scenarios.json / _bad.json
│   └── fixture_expression.json / _bad.json
├── tests/
│   ├── test_b17.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非题库、非运行时生成；无 `GEN_SEED`（随机生成夹具用的种子） |
| 前缀 | `IQ`（概念追问 `question_id`）、`BS`（业务场景 `scenario_id`）、`EX`（表达与模拟回答 `answer_id`）；独立构造，不复用上一章的 `RB`/`ST`/`QA` 夹具，不新建共享夹具 |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集/不是题库/不是公司面经；示例参数不是面试评分标准、不是招聘标准、不是公司流程 |
| 概念追问 | `question_id`、`topic`（7 类：`recsys_ranking`/`feature_sample`/`evaluation_experiment`/`search_ranking`/`advertising_calibration`/`risk_drift`/`deploy_monitoring_compliance`）、`question`、`one_line_conclusion`、`mechanism`、`business_landing`、`pitfall`、`boundary`、`source_ref`、`status`（`answered`/`partial`/`unverified`）、`unverified_note` |
| 业务场景 | `scenario_id`、`scenario_type`（6 类：`metric_drop`/`cold_start`/`imbalance_threshold`/`offline_online_gap`/`experiment_inconclusive`/`cost_latency`）、`goal`、`constraints`、`metric_definition`、`baseline`、`data_label`、`plan`、`evaluation`、`guardrail`、`risks`、`boundary`、`status`、`unverified_note` |
| 表达与模拟回答 | `answer_id`、`ref`（指向对应概念条目 `IQ…` 或业务场景条目 `BS…` 的编号）、`steps`（步骤名，允许值取自 `allowed_steps`（允许的步骤名）5 值 `clarify`/`conclusion`/`mechanism`/`business_landing`/`boundary`，至少 `min_steps`（最少步数）=4 步，含 `required_steps`（必需步骤）3 值 `conclusion`/`mechanism`/`boundary`）、`conclusion`、`evidence_or_mechanism`、`limitation`、`unverified`、`status`、`unverified_note` |
| 判定规则 | 概念缺必填字段、`topic` 未知、过度声称词（被检字段含 `提升 30%`/`已上线系统`/`大厂必考`/`保证录用`）、条目 `status` 非法、`unverified` 缺说明 → `fail`；场景同理（含 `scenario_type` 校验）；表达缺必填字段、`steps` 不足/含未知步骤/缺必需步骤、红线词（`保证录用`/`包过`/`内推`/`月薪`/`押题`/`公司面经` 写在被检字段）、条目 `status` 非法、`unverified` 缺说明 → `fail`；`ref` 存在性不进默认单阶段校验（由 `practice.py` 的 `align_answers` 与挑战 1 校验，默认不因 `ref_not_found` 判 `fail`）；只查结构/字段/枚举/步骤/检查词，不评主观“答案质量”、不出分数 |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `concepts.topics` 7 值、`scenarios.scenario_types` 6 值、`expression.allowed_steps`（允许的步骤名）5 值、`expression.required_steps`（必需步骤）3 值（须为 `allowed_steps` 的子集）、`expression.min_steps`（最少步数）=4、`example_params.max_answer_seconds`（正整数示例参数）；校验只查结构/字段/枚举/步骤/检查词 |
| 步骤枚举口径 | `steps` 枚举对应 §5 回答结构（澄清/结论/机制/业务落点/边界）；§2 五段里的“常见坑”是内容字段不是枚举值 |
| 输出状态 vs 条目状态 | 阶段输出 `status` 四值 `ok`/`ok_with_skip`/`skip`/`fail`；夹具条目自身的 `status` 是 `answered`/`partial`/`unverified`，两层不要混 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实面试、招聘或 ATS；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是面试结果、不是招聘结果、不是模型评测；不写就业承诺、薪资、公司面经、内推、押题 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b17
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b17
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`interview_prep.py` 四个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-b/b17` 目录执行：

```powershell
cd code/shiguang/track-b/b17
python interview_prep.py concepts
python interview_prep.py scenarios
python interview_prep.py expression
python interview_prep.py summary
echo $LASTEXITCODE
python interview_prep.py concepts --fixture fixtures/fixture_concepts_bad.json
python interview_prep.py concepts --fixture out/does_not_exist.json
python interview_prep.py summary --out out/summary.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `concepts`：退出码 1，`status="ok_with_skip"`，`passed=2`（`IQ0001`、`IQ0002` 为 `answered`），`skipped` 含 `IQ0003`（`unverified`，原因取 `unverified_note`）。`ok_with_skip` 不是全通过。
- `scenarios`：退出码 0，`status="ok"`，`passed=2`，`failed=[]`。
- `expression`：退出码 1，`status="ok_with_skip"`，`passed=2`（`EX0001`、`EX0002` 为 `answered`），`skipped` 含 `EX0003`（`unverified`，原因取 `unverified_note`）。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"concepts":"ok_with_skip","scenarios":"ok","expression":"ok_with_skip"}`。
- 缺陷夹具 `concepts --fixture fixtures/fixture_concepts_bad.json`：退出码 1，`status="fail"`，`failed` 含 `IQ9001`（`invalid_topic`、`missing_one_line_conclusion`、`missing_mechanism`、`missing_business_landing`、`missing_pitfall`、`missing_boundary`、`missing_source_ref`）、`IQ9002`（`overclaim_marker`）、`IQ9003`（`unverified_without_note`）；`scenarios`/`expression` 缺陷夹具同理（含 `BS9001` 缺字段与 `invalid_scenario_type`、`BS9002` 过度声称、`BS9003` 缺说明；`EX9001` 缺 `ref`/`steps` 不足/缺必需步骤/缺字段、`EX9002` 红线词与未知步骤、`EX9004` `invalid_status`）。
- `expression` 缺陷夹具里 `EX9003`（`ref` 指向不存在的 `IQ9999`）不计入失败，作为 `unverified` 计 `skip`；`ref` 存在性只由 `practice.py` 的 `align_answers` 与挑战 1 校验，默认 `expression`/`summary` 不因 `ref_not_found` 判 `fail`。
- 副本先红后绿（把夹具改坏让检查失败，再改回让检查通过；不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\fixture_concepts.json,fixtures\fixture_scenarios.json,fixtures\fixture_expression.json out\copy\
notepad out\copy\fixture_concepts.json   # 把 IQ0001 的 one_line_conclusion 改成空字符串并保存
python interview_prep.py summary --fixtures out/copy
echo $LASTEXITCODE
```

把 `out\copy\fixture_concepts.json` 里 `IQ0001` 的 `"one_line_conclusion"` 改为 `""` 后，`summary` 应为 `status="fail"`、退出码 1；改回原值再跑，恢复 `status="ok_with_skip"`、退出码 1（`concepts` 的 `IQ0003` 与 `expression` 的 `EX0003` 仍跳过）。bash 用 `mkdir -p out/copy && cp fixtures/fixture_concepts.json fixtures/fixture_scenarios.json fixtures/fixture_expression.json out/copy/`（只复制 3 个正常夹具，不要带 `_bad`）。
- `python interview_prep.py concepts --fixture out/does_not_exist.json`：退出码 2，stderr 为 `error: 夹具不存在：...`，无 JSON 输出。
- `pytest`：预期主测试通过、练习 5 skipped（`tests/test_practice.py` 每个用例开头固定 `pytest.skip("TODO n")`；填完一个 `practice.py` 函数要删掉对应 skip 再跑）。
- `ruff check .`、`ruff format --check .`、`compileall -q .`：以本机实跑为准。

## 5. 练习 TODO（`practice.py`）

5 个函数：`concept_gaps`（概念问题列表：缺必填字段、`topic` 未知、过度声称词、`unverified` 缺说明）、`scenario_gaps`（业务场景问题列表：缺必填字段、`scenario_type` 未知、过度声称词、`unverified` 缺说明）、`expression_gaps`（表达问题列表：缺必填字段、`steps` 不足/未知步骤/缺必需步骤、红线词、`unverified` 缺说明）、`align_answers`（表达 `ref` 为空记 `missing_ref`，`ref` 不在概念/场景 id 中记 `ref_not_found`）、`combine_status`（整包状态汇总）。对应 `tests/test_practice.py`：每个用例开头固定写了 `pytest.skip("TODO n")`，所以不做时 5 skipped 是预期结果；填完一个函数要删掉对应 `pytest.skip` 再跑 `pytest` 才会真正执行断言。输入输出约定见 docstring。

工程门跑完后，在 `review-record.md` 的 `## 本次运行记录` 小节写清命令、结果、未验证项与日期（可在自己的副本上填写）；`RUNS.md` 列出预期结果与待读者复跑填写的实跑列。

## 6. 边界与未验证项

- 不重讲前置各章原理与同层内容；不重讲上一章《简历与项目讲述》的简历条目、量化写法、STAR 与项目追问证据对齐；不写具体公司面经、押题、薪资承诺、招聘平台内推、就业承诺；算法题、手撕与系统设计引用 E5（扩展册《面试与手撕代码》）只一句边界。
- 真实面试/在线评测/ATS 属 L3 类别地图，未实现、未验证，不作为 L1/L2 验收；ATS 只在 L3 表保留 1 行并回链上一章《简历与项目讲述》L3 地图。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实面试场景。`RUNS.md` 与 `review-record.md` 以实跑记录为准；未跑项标“未验证”。
