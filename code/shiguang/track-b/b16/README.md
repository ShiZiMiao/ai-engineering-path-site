# B16 简历与项目讲述：静态 JSON 夹具上的简历条目、STAR 与追问检查

> **数据声明**：本目录 `fixtures/` 下的 JSON 文件是**测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经**。夹具静态、只读、无 `GEN_SEED`、不在运行时生成；前缀固定为 `RB`（简历项目条目）、`ST`（STAR 讲述）、`QA`（常见追问与证据对齐），使用独立构造项目示例，不复用 B15 的 `LP`/`RT`/`CL` 夹具。每个夹具文件都带 `_notice` 字段；阈值、窗口、状态是**示例参数，不是招聘标准、不是公司流程**。本目录不联网、不调用招聘/面试/ATS 平台 API、不使用 GPU、不需要 API key。**夹具有改动请复制到 `out/` 副本后再检查，不改夹具源。**

本目录是方向 B 第 16 章（B16）《简历与项目讲述》的专属代码：简历项目条目与量化四件套检查（`bullets`）、STAR 项目讲述检查（`star`）、常见追问与证据对齐检查（`followups`）、三阶段汇总（`summary`），以及 5 个练习 TODO 与测试。Python 3.12；只用标准库；CPU-only、离线；无 GPU、无 API key、无 Docker、无云账号。

## 1. 目录

```text
code/shiguang/track-b/b16/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与 venv
├── resume_story.py          # CLI：bullets / star / followups / summary
├── practice.py              # 5 个练习 TODO；不做时 pytest.skip
├── fixtures/
│   ├── contract.json        # 检查规则与示例参数（只读）
│   ├── fixture_resume.json / _bad.json
│   ├── fixture_star.json / _bad.json
│   └── fixture_followups.json / _bad.json
├── tests/
│   ├── test_b16.py          # 主测试
│   └── test_practice.py     # 练习断言（未实现自动 skip）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `fixtures/` 静态 JSON 测试夹具，非数据集、非运行时生成；无 `GEN_SEED` |
| 前缀 | `RB`（简历项目条目 `bullet_id`）、`ST`（STAR 讲述 `star_id`）、`QA`（常见追问 `qa_id`）；独立构造项目示例，不复用 B15 夹具，不新建共享夹具 |
| 声明的字段 | 每个夹具文件都有 `_notice`：测试夹具/构造示例，不是数据集；示例参数不是招聘标准、不是公司流程 |
| 简历项目条目 | `bullet_id`、`project`、`role`、`scope`、`action`、`result`、`baseline`、`metric_definition`、`window`、`evidence`（`artifact` + `locator` 列表）四件套必填、`limitation`、`status`（`verified`/`unverified`）、`unverified_note`；区间/样本量不设字段，只写在 `result` 或 `limitation` 自由文本，不因缺区间判 `fail` |
| STAR 讲述 | `star_id`、`project_ref`、`situation`、`task`、`action`、`result`、`role`、`evidence`（工件 + 字段位置）、`can_say`、`cannot_say`、`unverified`、`short_version_consistent`、`short_conclusion`、`long_conclusion`、`status`；S/T/A/R 四段必填；`short_conclusion` 与 `long_conclusion` 文本须一致（`short_conclusion`/`long_conclusion` 为两版结论，不一致记 `short_version_mismatch`）；不出现 `learning` 字段，校验不查 Learning |
| 常见追问 | `qa_id`、`bullet_ref`（追问对应的条目 `bullet_id`，如 `RB0001`）、`category`（数据与切分/泄漏、基线、指标口径、离线与线上、复现、取舍与成本、上线状态、合规隐私、失败与限制，对应 `data_split`/`baseline`/`metric`/`offline_online`/`reproducibility`/`tradeoff_cost`/`launch_scope`/`compliance_privacy`/`failure_limit`）、`question`、`answer`、`evidence`（工件 + 字段位置）、`limitation`、`status`（`answered`/`partial`/`unverified`）、`unverified_note` |
| 判定规则 | 条目缺四件套任一项、缺 `project`/`role`/`scope`/`action`/`result`/`limitation`、证据缺少 `artifact`/`locator`、`role` 含角色夸大检查词（`独立完成团队`/`独立搭建团队`）、`result` 含过度声称检查词（`上线系统`/`提升 30%`/`保证录用`）→ `fail`；`unverified` 缺 `unverified_note` → `fail`，有说明 → `skip`；STAR 缺 S/T/A/R 或 `role`/`can_say`/`cannot_say`/`unverified`、缺证据、`short_version_consistent` 不为 `true`、两版结论文本不一致、`status` 非 `verified`/`unverified` → `fail`；追问类别不在契约九类、缺 `bullet_ref`/`question`/`answer`/`limitation`、缺证据、`unverified` 缺说明 → `fail`；`summary`：任一 `fail`→`fail`，含 `skip` 且通过→`ok_with_skip`，全 `ok`→`ok` |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误（缺失文件、非法 JSON、缺 `_notice`、契约缺失或非法）→stderr `error:` + 退出 2。PowerShell 用 `echo $LASTEXITCODE` 查看，bash 用 `echo $?` |
| 输出字段 | `stage`、`status`、`passed`、`failed`（`id`/`field`/`reason`）、`skipped`（`id`/`reason`）、`note`；`summary` 另有 `stages`（三阶段各自 `status`） |
| 契约 | 脚本启动时读取 `fixtures/contract.json`：校验 `bullets.four_required`、`star.segments`、`followups.categories` 与 `example_params.window_days`（正整数示例参数）；各阶段必填字段（`required_fields`）、四件套（`four_required`）、状态值（`statuses`）、STAR 分段（`segments`）、追问类别（`categories`）与角色/过度声称检查词都从契约读取，契约未写时回退内置默认值；契约缺失或字段非法退 2 |
| 只读边界 | 夹具只读；手工改动复制到 `out/` 副本再用 `--fixture`/`--fixtures` 跑；`out/` 已忽略，不提交、不发布 |
| 边界 | 不做真实投递、面试、ATS 或招聘；`pytest`/`ruff`/`compileall` 是软件测试与静态校验，不是招聘结果、不是面试结果、不是模型评测；不写就业承诺、薪资、公司面经、内推 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b16
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b16
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。脚本只用标准库；`pytest`/`ruff` 是开发依赖，首次安装联网一次，装完后全部离线运行。macOS/Linux 本机未验证。

## 4. 命令链与预期输出

先按第 3 节建 venv 并装 `requirements.txt`（`resume_story.py` 四个命令只用标准库，不装依赖也能跑；`pytest`/`ruff` 需装好依赖）。在 `code/shiguang/track-b/b16` 目录执行：

```powershell
cd code/shiguang/track-b/b16
python resume_story.py bullets
python resume_story.py star
python resume_story.py followups
python resume_story.py summary
echo $LASTEXITCODE
python resume_story.py bullets --fixture fixtures/fixture_resume_bad.json
python resume_story.py bullets --fixture out/does_not_exist.json
python resume_story.py summary --out out/summary.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

bash / macOS / Linux 把 `echo $LASTEXITCODE` 换成 `echo $?`。`--fixture`/`--fixtures` 的相对路径按调用者当前工作目录（cwd）解析，默认夹具指向本目录 `fixtures/`。

预期（以本机复跑为准，读数不预填）：

- `bullets`：退出码 1，`status="ok_with_skip"`，`passed=2`（`RB0001`、`RB0002` 为 `verified` 且四件套齐全），`skipped` 含 `RB0003`（`unverified`，原因取 `unverified_note`）。`ok_with_skip` 不是全通过。
- `star`：退出码 0，`status="ok"`，`passed=2`，`failed=[]`。
- `followups`：退出码 1，`status="ok_with_skip"`，`passed=2`（`QA0001` 为 `answered`、`QA0002` 为 `partial`，都计入 `passed`），`skipped` 含 `QA0003`（`unverified`，原因取 `unverified_note`）。
- `summary`：退出码 1，`status="ok_with_skip"`，`stages={"bullets":"ok_with_skip","star":"ok","followups":"ok_with_skip"}`。
- 缺陷夹具 `bullets --fixture fixtures/fixture_resume_bad.json`：退出码 1，`status="fail"`，`failed` 含 `RB9001`（`missing_baseline`、`missing_metric_definition`、`missing_window`、`missing_evidence`、`missing_role`、`overclaim_marker`）、`RB9002`（`role_overclaim`、`missing_artifact_or_locator`、`unverified_without_note`）、`RB9003`（`invalid_status`）；`star`/`followups` 缺陷夹具同理。
- 副本先红后绿（不改 `fixtures/` 源）。PowerShell：

```powershell
mkdir out\copy
Copy-Item fixtures\fixture_resume.json,fixtures\fixture_star.json,fixtures\fixture_followups.json out\copy\
notepad out\copy\fixture_resume.json   # 把第一条的 baseline 值改成空字符串并保存
python resume_story.py summary --fixtures out/copy
echo $LASTEXITCODE
```

把 `out\copy\fixture_resume.json` 里 `RB0001` 的 `"baseline"` 改为 `""` 后，`summary` 应为 `status="fail"`、退出码 1；改回原值再跑，恢复 `status="ok_with_skip"`、退出码 1（`bullets` 的 `RB0003` 与 `followups` 的 `QA0003` 仍跳过）。bash 用 `mkdir -p out/copy && cp fixtures/fixture_resume.json fixtures/fixture_star.json fixtures/fixture_followups.json out/copy/`（只复制 3 个正常夹具，不要带 `_bad`）。
- `python resume_story.py bullets --fixture out/does_not_exist.json`：退出码 2，stderr 为 `error: 夹具不存在：...`，无 JSON 输出。
- `pytest`：预期主测试通过、练习 5 skipped（`tests/test_practice.py` 每个用例开头固定 `pytest.skip("TODO n")`；填完一个 `practice.py` 函数要删掉对应 skip 再跑）。
- `ruff check .`、`ruff format --check .`、`compileall -q .`：以本机实跑为准。

## 5. 练习 TODO（`practice.py`）

5 个函数：`bullet_gaps`（条目问题列表：四件套、角色夸大、过度声称；不因缺区间判问题，不查 Learning）、`star_gaps`（STAR 问题列表：缺 S/T/A/R、缺证据、角色/边界缺失、两版不一致）、`followup_gaps`（追问问题列表：缺证据、缺限定、答案为空、`unverified` 缺说明、类别未知）、`align_followups`（追问的 `bullet_ref` 不存在或证据指针不在该条目 `evidence` 中）、`combine_status`（整包状态汇总）。对应 `tests/test_practice.py`：每个用例开头固定写了 `pytest.skip("TODO n")`，所以不做时 5 skipped 是预期结果；填完一个函数要删掉对应 `pytest.skip` 再跑 `pytest` 才会真正执行断言。输入输出约定见 docstring。

工程门跑完后，在 `review-record.md` 的 `## 本次运行记录` 小节写清命令、结果、未验证项与日期（可在自己的副本上填写）；`RUNS.md` 列出预期结果与待读者复跑填写的实跑列。

## 6. 边界与未验证项

- 不重讲上一章《上线、复盘与作品集》的证据链、四入口、六段项目故事与追问应答；不重讲 B11–B14 部署、推理、监控与合规同层；不教简历模板排版、投递平台操作、内推与薪资谈判；本方向八股与业务场景归下一章，E5 只一句边界。
- 真实投递/面试/ATS 属 L3 类别地图，未实现、未验证，不作为 L1/L2 验收。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实平台。`RUNS.md` 与 `review-record.md` 在写作环境未执行命令，全部标“未跑/未验证”；调度方复跑后回填。
