# B2 评测体系：评测报告核对器与薄壳

> **数据声明**：本目录 `fixtures/` 的评估报告是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**。所有数值均为手写示例，不是任何真实模型结果，也不作为验收标准答案。本目录不调用真实模型/API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 2 章（B2）的专属薄壳与练习：只做构造评测报告的字段核对、练习与文档，不重复实现指标、区间、校准、回归评测或门禁（这些由公共模块 `code/shiguang/common/evaluation/` 提供，公共源已落地并实跑）；切分与泄漏检查由 B1 的公共数据管道包 `code/shiguang/common/data-pipeline/` 的 `check` 提供（同样已落地）。Python 3.12；CPU-only、离线；无 GPU、无 API key、无 Docker。

## 1. 目录

```text
code/shiguang/track-b/b02/
├── README.md            # 本文件
├── requirements.txt     # pytest、ruff（版本与公共模块/基础册对齐）
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── report_check.py      # 构造评估报告字段核对器（只核对，不计算指标）
├── practice.py          # 4 个 TODO；未实现项 pytest.skip
├── fixtures/            # 两份构造评估报告（完整 + 缺失），不是数据集
├── tests/               # pytest：核对器通过/失败、禁用术语、夹具标注
├── EVAL_PROTOCOL.md     # 构造示例评测协议/评测卡
├── RUNS.md              # 实际跑过的命令与结果（待回填）
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | 本目录 `fixtures/` 两份手写构造评估报告；**构造示例/测试夹具，不是数据集**；字段值为示例，不是模型结果 |
| 与基础册第 29 章样本 | 本章 §1 只读点名基础册第 29 章登记的合成键盘评估样本；本目录不调用、不复制其生成器，不写其读数，不改其切分；不以它作新报告/新调参 |
| 与公共模块 | 指标、一致率、区间、校准、回归门禁以 `code/shiguang/common/evaluation/` 为唯一真源（`main.py` 子命令 `metrics`/`agreement`/`interval`/`calibration`/`gate`/`judge`）；切分与泄漏检查以 `code/shiguang/common/data-pipeline/` 的 `check` 为唯一入口（夹具 `fixture_timestamp_leak.csv`、契约 `contract.json`）；本目录不重复实现 |
| 术语 | 统一用“模型能力回归评测”或“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不新增数据事实/字段/ID/seed/切分/gold；不改任何已登记教学数据；不写平台真实结论/模型能力结论/榜单 |

`fixtures/constructed_eval_report_complete.json` 与 `fixtures/constructed_eval_report_missing.json` 均含 `_note` 标明构造示例，文件头与 `fixtures/README.md` 均标注“构造示例/测试夹具，不是数据集”。

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b02
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b02
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 4. 命令与预期输出

```powershell
python report_check.py --report fixtures/constructed_eval_report_complete.json --out out/report_check_complete.json
python report_check.py --report fixtures/constructed_eval_report_missing.json --out out/report_check_missing.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准）：

- 完整报告：退出码 0，`status="pass"`、`missing_fields=[]`、`banned_terms=[]`、`warnings=[]`。
- 缺失报告：退出码 1，`status="fail"`，`missing_fields` 包含 `eval_set_version`、`split`、`baseline`、`not_applicable`、`risks` 及缺失的 `ci`、`latency_p95_ms` 等字段。
- 报告字段完整但含禁用术语（如“模型回归评测”）：退出码 1，`status="fail"`、`banned_terms` 列出该术语、`missing_fields=[]`、`warnings` 写明建议。
- `pytest`：核对器 5 条测试通过；4 条练习 TODO 默认 skipped。
- 退出码：0 字段完整且无禁用术语；1 有缺失项或禁用术语；2 输入/参数错误（文件不存在、非法 JSON、顶层不是对象）。

`out/` 只放运行报告，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与未验证项

- 公共源 `book/common/evaluation/`、`code/shiguang/common/evaluation/` 与 B1 的 `code/shiguang/common/data-pipeline/` 已落地并有调度方实跑记录；本目录按任务书裁决（2026-12-23）保持 B 侧薄壳，不重复实现指标/区间/门禁/泄漏检查。必做 3 的切分与泄漏演练走数据管道包 `check`（跑法见 `book/track-b/02-evaluation-system.qmd` 必做 3）；需要公共源 CLI 时直接调用其 `main.py`，不复制实现。
- 未验证项：`report_check.py` 与 `pytest` 本轮修改后未在作者环境实跑（待调度方复跑）；`book/common/evaluation/body.qmd` 与生成章同步后 `build_track_common.py --check` 待调度方复跑；`quarto render book/track-b` 未做；macOS/Linux、CI 结果以实际运行为准；`ruff` 未安装时 `python -m ruff check .` 会报模块不存在。
- 本章 §1 保持通用离线评估工作日场景；只读点名“基础册第 29 章登记的合成键盘评估样本”，不写行数、字段、读数或 `§6.x`；不新增 `docs/case-shiguang.md` 条目。
