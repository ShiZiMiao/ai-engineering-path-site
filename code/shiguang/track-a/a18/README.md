# A18 增长：埋点、反馈闭环、灰度（离线教学代码）

本目录是 A18 的教学代码：在 A5/A12/A15/A16/A17 交付物之上，离线演示**增长侧闭环**——事件埋点契约与校验（事件字典、幂等去重、事件时间/处理时间、PII 拒绝）、指标口径与看板汇总（口径卡、切片下限、无数据返回 `None`）、反馈闭环（分类法、状态流、SLA、去重合并、闭环率）、增长侧分阶段灰度与护栏决策（多阶段、人群分段、曝光记录、数据质量 double-check、`expand`/`hold`/`rollback` 与记录字段），以及配套离线检查脚本 `main.py` 与可离线运行的 pytest。

> **数据声明**：`data/` 是 `data.py` 运行时生成的合成**测试夹具**（事件 94 条 `XE…`、反馈 12 条 `XF…`、卖家 60 个 `XS…`、曝光 `XG…`、`gen_seed=3081`、`license=教学示例`、`source=synthetic`、ID 前缀泛化），**不是数据集、不是平台真实埋点日志/用户反馈/增长读数，不进入案例圣经**；`fixtures/` 全部是**测试夹具，不是数据集**；事件契约、分类法、状态流、SLA、切片下限、灰度比例与护栏阈值均为**示例参数**，不是平台规则、埋点规范或 SLO。本章不做 train/dev/test 切分，所以没有 `split_seed`。
> 运行时代码只用 Python 3.12 标准库；**不调用真实埋点 SDK/分析平台/工单/灰度平台/监控服务、不联网、不用 GPU、不需要 Docker 或云账号**；不 import、不复制、不重跑 A17 或 A11–A16 目录与脚本。
> **分工**：A17 管版本发布可控（发布门、版本指针、特性开关、确定性分桶、回滚实现与审计链）；A18 管增长侧放量与护栏决策（多阶段、人群分段、曝光记录、放量决策固定顺序、数据质量 double-check）。本目录回滚只沿用“关开关、切版本指针、追加审计事件、写复盘记录”口径并只读字段，不实现发布门与哈希链。

## 0. 只读与边界

- 不改 A1–A17、公共模块、公共夹具、`docs/case-shiguang.md`；不新增数据事实、案例圣经条目、平台读数；不写平台真实埋点日志/用户反馈/转化率/增长收益。
- 不重讲 A5 鉴权/请求日志、A12 评测方法、A13 部署/回滚清单、A15 采集/告警/事故、A16 合规、A17 发布门/对象存储/审计哈希链；不展开 A/B 实验设计（只做“灰度 ≠ 实验”“观察性看板 ≠ 因果”两处边界短对照，回链基础册第 25 章与 B9/B10，不在本目录实现）。
- 真实埋点 SDK/事件网关、分析/看板/BI 平台、反馈工单、特性开关/灰度/实验平台、监控告警平台属 L3 地图，**未验证、不纳入统一验收**。
- 本目录只读 `fixtures/`、`data/`；运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交、不发布）；`data/` 由 `python main.py data` 运行时生成，同样不提交。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-a/a18
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a18` 目录执行：

```powershell
python main.py data
python main.py cases
python main.py run
python main.py defects
python main.py rollout
python main.py rollout --fixture fixtures/rollout_guardrail_breach.json
python main.py rollout --fixture fixtures/rollout_ok.json --stage stage_2
python main.py rollout --fixture fixtures/rollout_data_quality_bad.json
python main.py check
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 预期（复跑以实际输出为准，本机读数不预填） |
|---|---|
| `python main.py data` | 生成 `data/events.jsonl`（94 条）、`data/feedback.jsonl`（12 条）、`data/sellers.json`（60 个）、`data/exposures.jsonl`（`stage_1` 曝光）与 `data/summary.json`（`gen_seed=3081`、`event_count=94`、`feedback_count=12`、`seller_count=60`、`license=教学示例`、`source=synthetic`）；退出 0 |
| `python main.py cases` | 逐条跑 `fixtures/event_cases.json` 的 `cases`（9 条，逐条打印原因码与 `destination`：`accepted`/`quarantined`）与 `dedup_cases`（1 条重复 `event_id`：首条 `accepted`、次条 `dropped`），以及 `fixtures/feedback_cases.json`（7 条校验 + 8 条状态流转），打印 `expected`/`actual`/`matched`；全部一致 `status="ok"`、退出 0，有不一致 `status="fail"`、退出 1 |
| `python main.py run` | 先读 `data/` 跑事件校验/质量标记、漏斗口径（显式传 `window_start = BASE_TIME=1800000000`，`funnel.window_start=1800000000`、`window_end=1800604800`、`events_in_window=94`、`events_outside_window=0`）、反馈闭环（`feedback.overdue_open=["XF0005","XF0006","XF0007"]`，只算 `new`/`triaged`/`in_progress`；`resolved` 不在内）、曝光汇总与正常放量夹具；正常 `status="ok"`、`funnel.denominator=40`、`rates.decision_rate=0.75`、`rates.publish_rate=0.6`、`feedback.closure_rate=0.5`、`rollout.decision="expand"`、退出 0；未先跑 `data` 则 `status="error"`、退出 2 |
| `python main.py defects` | 复制 4 个缺陷夹具到 `out/defects/` 并逐个校验：护栏越线 → `rollback`、数据质量异常 → `hold`、阈值非数值 → `hold`、未知阶段 → `error`；4 个都按预期 → `status="fail"`、`all_blocked_as_expected=true`、退出 1（先红）；有没拦住 → `status="error"`、退出 2 |
| `python main.py rollout` | 默认读 `fixtures/rollout_ok.json`：`decision="expand"`、`reasons=[]`、`status="ok"`、退出 0（进入下一阶段，仍需人工确认） |
| `python main.py rollout --fixture fixtures/rollout_guardrail_breach.json` | `decision="rollback"`、`reasons=["guardrail_breached:error_rate","guardrail_breached:negative_feedback_rate"]`、`status="fail"`、退出 1；`record` 含 `toggle="off"`、`version_pointer.active_after="a18-v0.1"`、`audit_event`、`retro_record`；结果写 `out/rollout/rollout_guardrail_breach.json` |
| `python main.py rollout --fixture fixtures/rollout_data_quality_bad.json` | `decision="hold"`、`reasons=["data_quality_issue"]`、退出 1；先查埋点与数据质量再谈放量 |
| `python main.py rollout --fixture fixtures/rollout_ok.json --stage stage_2` | 覆盖阶段为 `stage_2`（30%、只放 `new` 卖家）：`decision="expand"`、退出 0；未知阶段（如 `stage_9`）→ `status="error"`、退出 2 |
| `python main.py check` | 离线检查逐项 `[PASS]`/`[FAIL]`，最后 `check 汇总：N/N 通过`；不是模型评测、增长评估、安全审计或合规结论 |
| `python -m pytest -q` | `practice.py` 4 个 TODO 未实现时 `tests/test_practice.py` 4 条 `skipped` 属正常，不是环境问题；未先生成 `data/` 时 `tests/test_a18.py::test_cli_data_run_check_and_exit_codes` 用 `tmp_path` 自生成数据，不依赖仓库 `data/` |
| `python -m ruff check .` / `--format --check .` / `python -m compileall -q .` | 工程门；读数以本机实跑为准，见 `RUNS.md` |

改完 `out/defects/` 副本后单类重跑看先红后绿，例如把 `out/defects/rollout_guardrail_breach.json` 的 `observed.error_rate` 改回 `0.01`、`observed.negative_feedback_rate` 改回 `0.05` 后：

```powershell
python main.py rollout --fixture out/defects/rollout_guardrail_breach.json
```

> 退出码：`0` 仅当 `status="ok"` 且 `decision="expand"`；`1` 为 `fail`/`hold`/`rollback`/阻断（缺陷按预期被拦也是 `fail`）；`2` 参数、输入或契约错误（`status="error"`，如未知阶段、夹具不可读）。

## 3. 文件与模块

```text
a18/
├── data.py            # 合成测试夹具：事件 94 + 反馈 12 + 卖家 60 + 曝光；gen_seed=3081（无切分，无 split_seed）
├── tracking.py        # 埋点契约、事件校验、幂等去重、事件时间/处理时间、PII 拒绝
├── metrics.py         # 口径卡、漏斗/转化、切片下限、无数据返回 None
├── feedback.py        # 分类法、状态流、SLA、去重合并、闭环率与未闭环清单
├── rollout.py         # 分阶段灰度、分段、曝光记录、护栏、放量决策与回滚记录字段
├── main.py            # CLI：data / cases / run / defects / rollout / check
├── practice.py        # 4 个 TODO，默认 skip
├── fixtures/          # 测试夹具（不是数据集）
├── tests/             # test_a18.py + test_practice.py
├── README.md / RUNS.md / CHECKLIST.md / DATA_CARD.md / review-record.md
├── requirements.txt / pyproject.toml / .gitignore
```

## 4. 练习

`practice.py` 有 4 个 TODO：`validate_event`、`funnel_metrics`、`feedback_closure`、`rollout_decision`，约定见 docstring（与 `tracking.py`、`metrics.py`、`feedback.py`、`rollout.py` 同源）；未实现时 `tests/test_practice.py` 4 条断言自动 `skipped`，属正常，不是环境问题；实现一个删掉对应 skip 即可看到断言通过。

## 5. 数据与边界提示

- `fixtures/` 与 `data/` 全部是**测试夹具**，不是数据集、不是平台真实埋点日志/用户反馈/增长读数，不进入案例圣经；阈值、SLA、切片下限、灰度比例与护栏阈值为示例参数。
- 看板读数是构造夹具上的算术，**不等于因果**；分阶段灰度**不是 A/B 实验**，实验设计只回链基础册第 25 章与 B9/B10。
- 回滚记录只输出字段（开关、版本指针、审计事件、复盘记录）；发布门、哈希链、对象存储与回滚实现归 A17，本节不重跑。
- 真实埋点 SDK/分析平台/工单/灰度平台/监控平台属 L3 地图，**未验证**。
