# C5 review record

> 状态：第 3 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-c`（见 `RUNS.md`）。

> 状态：第 1 轮修改（`stage=draft`）；起草会话未获 Python/pytest/ruff/quarto 执行授权，仅做静态修改；2026-12-24 调度方首轮实跑记录见 `RUNS.md`（8 passed、4 skipped、ruff/compileall 通过）；第 1 轮修改后**待调度方复跑并送审**。

## 意图

为方向 C 第 5 章（C5）《监控与 MLOps》维护 C 册 wrapper `book/common/monitoring-mlops/wrapper-c.qmd`、生成章 `book/track-c/05-monitoring-mlops.qmd` 与 C 册专属 `code/shiguang/track-c/c05/`（串场演练、缺陷副本演练、练习与测试）。公共核心正文 `book/common/monitoring-mlops/body.qmd` 与共享代码 `code/shiguang/common/monitoring-mlops/` 由公共源任务产出，本任务只读复用；本轮审核要求同步修正公共源与 C5 两侧的正文/代码/夹具口径。

## 改动

- 新增 `book/common/monitoring-mlops/wrapper-c.qmd`：YAML `crossref`、H1 `# 监控与 MLOps`、一行层级摘要 + 折叠 callout、§1“这份工作的真实一天”（文字场景，无专属图）、固定收束句、共享标记占位、章末练习与验收（必做 7 / 选做 3 / 挑战 1 / 验收 / 自检 / 用时 / 下一章问题 / 主流做法）。
- 新增生成章 `book/track-c/05-monitoring-mlops.qmd`：共享段取当前 `body.qmd`（md5 与 `body.qmd` 一致）；`book/common/modules.json` 已登记 `monitoring-mlops`（调度方补），由 `build_track_common.py` 校验。
- 新增 `code/shiguang/track-c/c05/`：`monitoring_drill.py`（`run`/`defects` 两模式，只读调用公共六个子命令、`out/defects/` 副本构造、0/1/2 退出码）、`practice.py`（4 个 TODO）、`tests/test_c05.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`。
- `book/track-c/_quarto.yml` 与 `book/track-c/index.qmd` 加入 C5 供本地预览（不改主 `book/_quarto.yml`、`_quarto-publish.yml`，不写 `published.txt`）；`index.qmd` 共用公共源说明改为与 `modules.json` 一致（C1–C5 对应 A11+B1 / A12+B2 / A13+B11 / A14+B12 / A15+B13）。
- 第 1 轮修改（按主编审核与读者试读）：
  - `body.qmd` / 生成章：§3 Trace 重试 Span 图与文字改为“与失败工具 Span 并列挂在 Agent 下”；§4 错误预算改为“夹具示例、非实测”并说明来自 `alerts` 的 `slo_observations`；抑制（Inhibition）改为只点名，治理口径与代码一致；`incident` 行退出码区分“记录缺字段 1”与“缺文件/非法 JSON/缺契约 2”；§8 命令块加分组注释；§6 补 PSI 手算核对与最小漂移/质量面板设计；§1 的 `skip`/`fail` 语义写明；wrapper 层级与验收对齐公共源 L1/L2 分层；必做 4/5/6 与正文、夹具、代码一致（缺 `span_name`/孤立 Span/非法时间戳/时钟倒退/非法状态；错误预算用 `alerts`；漂移手算与面板）。
  - 公共代码 `mlops_gate.py`：`repro_manifest_linkage` 增加比较 `code_commit` 与 `data_version`；缺陷包因此新增 `repro_manifest_linkage` 失败项，测试加断言。`alerts.py`：去重后未保留首条的活跃规则通知改标 `suppressed_by_dedup`。`_selfcheck.py`：修正 `fixture_drift_current_small_sample.csv` 文件名错误（改为 `fixture_drift_small_sample.csv`）。
  - 公共 `README.md`、`CHECKLIST.md`、`review-record.md`：同步 `gate`/`incident` 退出码与 `repro_manifest_linkage` 口径、去重通知字段、`_selfcheck` 目录项；实跑状态改写为“首轮实跑见 RUNS.md，第 1 轮修改后待调度方复跑”。
  - `GLOSSARY.md`：登记 W2 监控相关术语（监控、可观测性、Trace ID、Span（追踪）、MLOps、SLI、SLO、错误预算、告警规则、数据漂移、概念漂移、标签漂移、输出漂移、PSI、评测门、事故复盘）。
- 第 2 轮修改（按试读意见）：
  - `body.qmd` §4 本节目标改为“能按 `metrics` 窗口算出错误率与 P95、用 `alerts` 的 SLO 观测算出错误预算”；§6 的 PSI 核对写明“非空桶直接用 `bin_details` 的 `baseline_pct`/`current_pct`，标 `smoothed` 的空桶先用 `empty_bin_epsilon`（本夹具 0.01）替换 0 再代入”；§8 命令块首行加注释“从仓库根执行；首次运行先按 README 建 venv、激活并 python -m pip install -r requirements.txt”；wrapper 必做 6 同步手算与空桶说明；生成章同步重建。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render` **未运行**；仅用 `grep`/`sed`/`md5sum` 做静态核对：生成章共享段与 `body.qmd` md5、wrapper 与生成章头尾一致、方向名/裸章号/手写图表号/内部案例编号/禁用词扫描、`GLOSSARY.md` 术语行数、`index.qmd` 与 `modules.json` 映射、公共 `tests/` 与夹具字段对照。
- 待调度方复跑：`scripts/build_track_common.py` 与 `--check`、`check_track_common.py`、`check_merged_numbering.py`；公共包与 `c05` 的 `pytest`/`ruff`/`compileall`、`monitoring_drill.py` 两模式；`quarto render book/track-c`；`scripts/count_cjk.py` 字数。

## 我查了什么

- 核对任务书 `pipeline/state/c05-task-book.md` 与公共源 `pipeline/state/common-monitoring-mlops-task-book.md` 的三个概念簇、首个 H2、六个子命令与 0/1/2 退出码、L1/L2 分层、wrapper 收束句与接口。
- 核对公共 `main.py` 的参数与输出字段，使 `monitoring_drill.py` 的 `_build_args` 与六子命令参数一一对应。
- 核对公共夹具默认行为：`alerts` 一条 firing、一条静默去重、一条观测跨度不足 `skip`；`drift` 不传 `--labels` 为 `ok_with_skip`；`gate` 正常包 `ok`、缺陷包新增 `repro_manifest_linkage` 失败；`incident` 正常记录 `ok`、缺必需字段为 `fail`（退 1）。
- 核对 `GLOSSARY.md` 原有条目：已有 `Request ID`、`结构化日志`、`静默改行为` 不同义，`span` 是第 43 章文本区间，故新增 `Span（追踪）` 并注明区别；`数据卡`、`模型卡`、`复现清单`、`runbook` 已存在不重复登记。

## 发现与已知限制

- 公共源 `body.qmd` 在起草期间持续更新，本轮又按审核意见修改；生成章已按最新 `body.qmd` 重新组装，需调度方复跑 `build_track_common.py --check` 确认与 `modules.json` 组装一致。
- 本轮修改后字数：wrapper、body 均略增；`scripts/count_cjk.py` 实跑口径以调度方为准（首轮 8,266 ≤ 8,300）；若超限先压 wrapper 例子。
- 抑制（Inhibition）只在正文点名，共享 `alerts.py` 不实现；已在正文与 README 写明，不再在练习中要求观察“抑制变化”。

## 结论

第 1 轮审核意见已按条落实：练习/正文/夹具三方事实一致，`metrics` 与 `alerts` 分工写明，`incident` 缺字段退出码修正，`gate` 复现清单版本一致性漏检已补，`_selfcheck` 文件名已修，第 1 轮 §1 `skip` 语义已改，Trace 重试 Span 图与夹具一致，L1/L2 分层与验收一致，漂移面板补齐，术语进入 `GLOSSARY.md`，`index.qmd` 映射已修，记录文件与 `RUNS.md` 状态统一。运行类检查待调度方复跑。
