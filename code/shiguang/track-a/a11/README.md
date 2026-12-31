# A11 数据管道与标注：A10 用量日志只读派生视图与构造夹具检查

> **派生视图声明**：本目录在运行时只读派生自 A10 构造用量日志 `code/shiguang/track-a/a10/fixtures/usage_log.json`（`R001–R007`），不改源、不复制源文件、不落盘数据行、不发布；本文件与数据卡是**教学运行产物**。
> **夹具声明**：`fixtures/fixture_request_log.csv` 与 `fixtures/constructed_double_label.csv` 是**构造示例/测试夹具，不是数据集**；不用于业务读数、不作为验收标准答案、不进入案例圣经。

本目录是方向 A 第 11 章（A11）《数据管道与标注》的册内出版与练习：只做 A10 构造用量日志的只读派生视图、角色映射与检查调用，不重造通用清洗/去重/切分/kappa（在公共模块 `code/shiguang/common/data-pipeline/`）。Python 3.12；CPU-only、离线；无 GPU、无 API key、无真实日志平台或标注平台。

## 1. 目录

```text
code/shiguang/track-a/a11/
├── README.md            # 本文件
├── requirements.txt     # pytest、ruff（工程门依赖，版本与 A5–A10 同批）
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── view.py              # 只读派生 A10 用量日志；不改源、不落盘
├── contract.json        # 派生视图角色映射；time/text/label/split 角色为 null
├── run_checks.py        # 调公共源 checks.run_checks，写 out/check.json 与 out/fixture_check.json
├── practice.py          # 4 个 TODO；未实现项 pytest.skip
├── fixtures/
│   ├── fixture_request_log.csv                 # 构造示例/测试夹具，不是数据集
│   ├── fixture_request_log_contract.json       # 构造日志夹具契约
│   └── constructed_double_label.csv            # 构造双标表，标注员甲/乙
├── tests/test_a11.py / tests/test_practice.py
├── DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
```

## 2. 数据与派生说明

| 项 | 设定 |
|---|---|
| 来源 | 运行时只读 `code/shiguang/track-a/a10/fixtures/usage_log.json`（A10 构造用量日志，非数据集） |
| 派生关系 | **派生视图，来源 A10 构造用量日志，不改源；教学运行产物**；不是新数据集 |
| 字段与行数 | `request_id`、`tenant`、`task`、`tier`、`input_tokens`、`output_tokens`、`cache_hit`、`fallback_used`、`batch`、`latency_ms`；共 7 行（`R001–R007`，复跑为准）；不新增字段/ID/seed/切分/标签 |
| 角色 | `id_col=request_id`；`group_col=tenant`；`time_col`/`text_col`/`label_col`/`split_col` 均为 `null` |
| 边界 | 无日期列、无文本列、无标签列、无 split 列，相关检查只能 `skip` 并写原因；`usage_log.json` 本身是 A10 构造夹具，不是平台真实账单或真实日志；不与 A10 的 `latency_samples.json`、`cache_cases.json` 合并 |
| 许可/隐私 | 数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名（派生视图无行字段 `license`；教学示例标签只写在卡片许可栏） |

`fixtures/fixture_request_log.csv`：14 行构造请求日志表，列 `rec_id, ts, group_id, note_text, label, license`（`FX301–FX314` 泛化前缀）；包含重复文本、近重复、`unknown` 许可、`[手机号]` 占位符、空文本、`label_echo` 故障注入点；**构造示例/测试夹具，不是数据集**。`fixtures/constructed_double_label.csv`：16 行二分类双标，列 `row, rater1, rater2`，标注员为甲/乙；**构造示例/测试夹具，不是数据集**。

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（从仓库根开始）：

```powershell
cd code/shiguang/track-a/a11
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux（本机未验证）：

```bash
cd code/shiguang/track-a/a11
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`view.py`、`run_checks.py`、`practice.py` 只用标准库；`pytest`、`ruff` 只用于工程门，安装需联网一次。

## 4. 命令与预期输出

在本目录（`code/shiguang/track-a/a11`）执行：

```powershell
python view.py
python run_checks.py
python run_checks.py --fixture
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 做什么 | 输出 |
|---|---|---|
| `python view.py` | 打印派生视图摘要 | JSON：`source`（派生视图声明）、`rows`、`columns`；不写业务读数、不落盘数据行 |
| `python run_checks.py` | 对派生视图跑公共源三类数据测试 | `out/check.json`（运行产物，不入 git）；`schema`/`distribution`/`leakage` 各含 `status`（`pass`/`fail`/`skip`）、`reasons`，`skip` 时含 `skipped` |
| `python run_checks.py --fixture` | 对构造日志夹具跑清洗→去重→切分后的三类检查 | `out/fixture_check.json`（运行产物）；含 `ledger` 摘要与三类状态；夹具不是数据集，读数不是业务读数 |
| `python -m pytest -q` | 软件测试 + 数据测试 | 用例覆盖派生只读、`skip` 原因、构造夹具三类检查、四类注入故障看红、构造双标 kappa；`practice` 的 4 个 TODO 默认 skip |
| `python -m ruff check .` / `python -m ruff format --check .` / `python -m compileall -q .` | 本地工程门 | 通过 / 已格式化 / 退出码 0 |

退出码：`run_checks.py` 0 无 `fail`；1 有 `fail`；2 参数或输入错误（源文件缺失、字段缺失、JSON 错误）。`skip` 不算失败，退出码仍为 0，但 `skipped` 会列出原因；`ok` 只表示没有 `fail`，不表示所有检查都执行过。

公共模块命令（在 `code/shiguang/common/data-pipeline/` 执行；A11 不复制它）：

```powershell
cd code/shiguang/common/data-pipeline
python main.py clean-dedup-split --input ..\..\track-a\a11\fixtures\fixture_request_log.csv --contract ..\..\track-a\a11\fixtures\fixture_request_log_contract.json --out-dir <临时目录>
python main.py check --input <临时目录> --contract ..\..\track-a\a11\fixtures\fixture_request_log_contract.json
python main.py kappa --pairs ..\..\track-a\a11\fixtures\constructed_double_label.csv
python main.py tests
```

## 4.1 字段对应关系

| 层面 | 唯一键 | 分组 | 其余字段 |
|---|---|---|---|
| A5 结构化日志 | `request_id` | `tenant_id` | `event/user_id/role/method/route/status/latency_ms/error_code` |
| A10 用量日志与 A11 派生视图 | `request_id`（一行一个请求） | `tenant`（同一租户） | `task/tier/input_tokens/output_tokens/cache_hit/fallback_used/batch/latency_ms` |
| a11 构造请求日志夹具 | `rec_id`（`FX301–FX314`） | `group_id`（同一租户一组） | `ts/note_text/label/license` |

三处是同一套角色语义的不同列名，由各自契约映射到 `id_col`/`group_col` 等角色；A5 的 `tenant_id` 与 A10 的 `tenant` 是同一租户概念，夹具的 `group_id` 只是构造示例里的列名，不新增平台字段。

> 具体计数以本机运行输出为准；正文与 README 不预填读数；`RUNS.md` 如实记录本机实跑/未运行项。

## 5. 派生视图与数据卡

- 派生视图只读 A10 `usage_log.json`：**不改源、不复制、不落盘数据行、不发布、不新增字段/ID/seed/切分/标签**。
- 数据卡、README 与派生说明三处标“派生视图，来源 A10 构造用量日志，不改源；教学运行产物”。
- 数据卡许可栏统一写“数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名”；行字段 `license` 只是来源标签，两层口径不混写。
- 复现清单：代码 commit 以仓库实际 commit 为准（本目录尚未提交时标“工作区版本”）、数据版本=`DATA_CARD.md`、config=`contract.json` 与 `fixtures/fixture_request_log_contract.json`、结果位置 `out/`（不入 git）、未验证项见 `review-record.md`。

## 6. 与 A4/A5/A10/A12–A16 的关系

- **A4**：PII 与不记录原文口径；A11 只引用并落在日志清洗/数据卡边界，不重做护栏实现。
- **A5**：结构化日志字段 `event/request_id/user_id/tenant_id/role/method/route/status/latency_ms/error_code` 与“绝不记录”清单；A11 只把字段当契约列角色示例，不重讲中间件/认证。
- **A10**：构造用量日志 `usage_log.json`、缓存命中/拒绝原因与回退标记；A11 只读复用为派生输入，不重讲路由/缓存/成本公式。
- **A12**：评测体系、模型能力回归评测与 LLM-as-judge；A11 不展开。
- **A13/A14/A15/A16**：部署与 CI/CD、推理优化、监控平台/Trace/看板、隐私合规；A11 只给边界，不写平台或法规。

## 7. 明确不做什么

真实平台日志/真实 PII/真实用户；真实标注平台或众包接入；安装或运行 Spark；模型训练/微调/模型评测；修改 A1–A10 或公共代码；新增数据事实/ID/schema/seed/gold；改 `docs/case-shiguang.md`；低代码/Agent 平台教程与就业承诺。
