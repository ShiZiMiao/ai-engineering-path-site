# A12 评测体系：评测协议自检与薄封装

> **数据声明**：本目录 `fixtures/` 的协议与配对表是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**。所有数值均为手写示例，不是任何真实模型或平台的结果，也不作为验收标准答案。本目录不调用真实模型/API、不联网、无 GPU、无 API key。

本目录是方向 A 第 12 章（A12）《评测体系》的册内薄封装与练习：只做**评测协议自检**（字段核对 + 术语检查）与文档，不重复实现指标、区间、校准、回归门禁或构造桩 judge（这些由公共模块 `code/shiguang/common/evaluation/` 提供）。切分与泄漏复习复用公共 `code/shiguang/common/data-pipeline/` 的 `check`。Python 3.12；CPU-only、离线。

## 1. 目录

```text
code/shiguang/track-a/a12/
├── README.md                # 本文件
├── requirements.txt         # pytest、ruff（工程门依赖）
├── pyproject.toml           # ruff / pytest 配置
├── .gitignore               # 忽略 out/、缓存与临时产物
├── protocol_check.py        # 评测协议自检：核对必填字段与禁用/混用术语
├── practice.py              # 4 个 TODO；未实现项 pytest.skip
├── EVAL_PROTOCOL.md         # 构造示例评测协议（对应完整夹具）
├── RUNS.md                  # 实际跑过的命令与结果（待回填）
├── CHECKLIST.md             # 自检清单、已知项
├── review-record.md         # AI 生成代码审查记录
├── fixtures/
│   ├── README.md                              # 夹具声明
│   ├── constructed_protocol_complete.json     # 完整协议（构造示例）
│   ├── constructed_protocol_missing.json      # 故意缺字段（构造示例）
│   └── constructed_pair_checks.csv            # 12 行配对通过标记（构造示例）
└── tests/
    ├── test_a12.py
    └── test_practice.py
```

## 2. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 指标（分类/回归/排序/偏好） | `common/evaluation/metrics.py` | 不重复实现 |
| 一致率 / Cohen's kappa | `common/evaluation/agreement.py` | 不重复实现 |
| Wilson / 配对差值区间 | `common/evaluation/intervals.py` | 不重复实现 |
| 校准、ECE / Brier | `common/evaluation/calibration.py` | 不重复实现，不验收 |
| 构造桩 judge | `common/evaluation/judge_stub.py` | 不重复实现，不验收 |
| 模型能力回归门禁 | `common/evaluation/gate.py` | 不重复实现，不验收 |
| **协议字段与术语自检** | 本目录 `protocol_check.py` | A 册专属薄封装 |
| 训练 smoke test / 复现核对 / 污染检查 / judge 偏差 | C2 侧（`track-c/c02/`） | 不复制、不进 A12 验收 |
| 评测集切分与泄漏复习 | `common/data-pipeline/` 的 `check` | 只读调用 |

**`protocol_check.py` 不是指标，也不是模型能力门禁**：它只核对 `EVAL_PROTOCOL.md` 对应 JSON 的必填字段（评测集版本、切分、seed、主指标与护栏、切片与样本量、区间、成本与延迟、复跑命令），并检查禁用或混用的术语（如“模型回归评测”）。字段缺失或术语违规时可返回非零（退出码 1）供自检用，但不产出任何指标结论，也不替代公共包的 `gate`。

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-a/a12
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-a/a12
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`protocol_check.py` 只用标准库；`pytest`、`ruff` 只用于工程门，安装需联网一次。

## 4. 命令与预期输出

在本目录（`code/shiguang/track-a/a12`）执行：

```powershell
python protocol_check.py --protocol fixtures/constructed_protocol_complete.json
python protocol_check.py --protocol fixtures/constructed_protocol_missing.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 做什么 | 输出 |
|---|---|---|
| `python protocol_check.py --protocol <json>` | 核对协议必填字段与禁用术语 | `out/protocol_check.json`（运行产物，不入 git）；JSON 含 `status`（`pass`/`fail`）、`missing_fields`、`banned_terms`、`warnings` |
| `python -m pytest -q` | 软件测试：自检通过/失败路径与夹具声明；`practice` 的 4 个 TODO 默认 skip | 通过；4 skipped 表示 TODO 尚未实现，不是环境问题 |
| `python -m ruff check .` / `python -m ruff format --check .` / `python -m compileall -q .` | 本地工程门 | 通过 / 已格式化 / 退出码 0 |

退出码：**0** 字段齐全且无禁用术语（不含指标结论）；**1** 字段缺失或出现禁用术语；**2** 参数/输入错误（文件不存在、非法 JSON、非 JSON 对象）。`out/` 是运行产物，已在 `.gitignore` 中忽略，不提交、不发布。

公共模块命令（在 `code/shiguang/common/evaluation/` 执行；A12 不复制它，命令以该目录 README 为准）：

```powershell
cd code/shiguang/common/evaluation
python main.py metrics --task classification
python main.py metrics --task ranking
python main.py agreement
python main.py interval --input ..\..\track-a\a12\fixtures\constructed_pair_checks.csv --contract fixtures/contract.json
python main.py calibration
python main.py gate
python main.py judge
```

A12 配对夹具读取公共契约 `contract.json` 的 `paired_cols`（`sys_v1`/`sys_v2`）与 `bootstrap_seed=20261223`，**不新增 seed、不新增契约**；删掉临时契约副本里的 `bootstrap_seed` 后 `interval` 应退出码 2（公共同样要求显式 seed）。

## 5. 夹具说明

- `fixtures/constructed_protocol_complete.json`：**构造示例/测试夹具，不是数据集**；完整评测协议（评测集版本、切分、seed=0、主指标、护栏、切片与样本量、区间、成本与延迟、复跑命令、不适用、风险）。
- `fixtures/constructed_protocol_missing.json`：**构造示例/测试夹具，不是数据集**；故意缺必填字段，用于失败路径（退出码 1）。
- `fixtures/constructed_pair_checks.csv`：**构造示例/测试夹具，不是数据集**；12 行配对 0/1 通过标记，手写示例，不复用 A1/A2/A3 任何读数。
- 以上都不进 `docs/case-shiguang.md`，不写入 `summary.json`，不作为验收 gold。

## 6. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | 本目录 `fixtures/` 的三个构造示例；不是数据集 |
| 与 A1/A2/A3 的关系 | 只读点名 A2 的 `RQ.split`（dev 20/test 10）、`KB.split` 仅元数据与 test 只评一次记录；A3 的 13 个构造场景与 `evaluator.py` 的 `outcome`/`trajectory` 分表；**不重跑 A2 `eval --split test`、不改 A1–A11 读数** |
| 与 A10 的关系 | 只回链成本与延迟口径（成本表、P50/P95 护栏）；A/B 语境不指向 A10 |
| 与 A11 的关系 | 数据卡、数据测试 `pass/fail/skip`、`测试集 ≠ 评测集`；不重讲数据管道 |
| 术语 | 统一用“模型能力回归评测”或“退化评测”；不混用“测试集/评测集”；A/B 只作在线评估的黄金标准引子，实验设计留后续专门章 |
| 边界 | 不新增数据事实/ID/schema/seed/切分/gold；不改任何已登记教学数据；不写平台真实结论/模型能力结论/榜单 |

## 7. 与 A13 及后续的关系

- **A13《Docker、Linux 与上线部署》**：评测通过后的镜像、Linux 服务器、反向代理、HTTPS、日志与 CI/CD。
- **A15《监控与 MLOps》**：上线后的日志/指标/追踪、告警、回滚；A12 只把监控当反馈入口。
- **A16《合规与风险》**：隐私、版权与法规。
- **A18《增长：埋点、反馈闭环、灰度》**：灰度、埋点与反馈闭环；A/B 实验设计不在本章、留后续专门章。

## 8. 未验证项

- 真实 LLM-as-judge、外部评测集、真实模型/API/GPU：只作 L3 地图，未实现、未验证。
- 训练 smoke test、复现清单核对、污染检查、judge 偏差演示：属 C2 侧，不复制、不进 A12 验收。
- 本机实跑结果以 `RUNS.md` 为准；未跑项标“未验证”。
