# A15 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“待调度方实跑”；离线检查不是平台真实读数、模型评测或真实 judge 结果。
> 测试夹具，不是数据集；不用于业务读数/不作为案例数据引用；SLO/阈值/窗口为示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数。

## 1. 意图

在 A14 部署与推理优化之后，用离线 CPU-only 的教学代码接上“监控与 MLOps”：编排公共 `monitoring-mlops` 六个子命令、用 `out/` 副本做缺陷与 A 侧主线 9 项检查演练、留下 4 个 A 侧练习 TODO；不重复实现公共包，不做真实 APM/日志/追踪/告警/MLOps 平台，不调用 A12 回归门禁脚本。

## 2. 改动摘要

- 新增 `book/common/monitoring-mlops/wrapper-a.qmd`：YAML `crossref`、H1 `# 监控与 MLOps`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（回链 A2/A3/A5/A10/A11/A12/A13/A14 交付物；写明两层日志/Trace 口径与四组名词映射）、共享标记与章末（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 8 题 / 用时 / 下一章问题 A16 / 主流做法）。零新增图。
- 生成章 `book/track-a/15-monitoring-mlops.qmd`：由 `build_track_common.py` 同口径组装，共享段与 `body.qmd` 字节一致（md5 一致），wrapper 前后段与 `wrapper-a.qmd` 一致。
- 新增 `code/shiguang/track-a/a15/`：`observability_review.py`（六阶段编排 + `--mode defects` + `--mode service-review` 9 项检查 + `--keep-service-review`）、`practice.py`（4 个 TODO：`triage_a_symptom`、`alert_rule_gaps`、`error_budget`、`should_rollback_first`）、`tests/test_a15.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；不建 `fixtures/`。
- 预览挂载：按 A13/A14 先例补 `book/track-a/_quarto.yml` 的 `chapters` 与 `.github/workflows/track-a.yml` 的依赖安装行与 `for d in ... a15` 离线循环；未动主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`book/track-a/index.qmd`、`published.txt`，不发布。
- 按两轮审核意见同步公共 `book/common/monitoring-mlops/body.qmd` 的文字澄清与夹具声明用词（检查逻辑、契约字段、夹具数值未改），并同步 B13/C5 生成章共享段；`book/common/modules.json` 中 `monitoring-mlops` 三册目标 `pending` 均为 `false`。

## 3. 我跑了什么

- 作者环境**未执行命令**：`observability_review.py`、`pytest`、`ruff check .`、`ruff format --check .`、`compileall`、`build_track_common.py --check`、`check_merged_numbering.py`、`quarto render`、`count_cjk.py` 均未执行（工具权限拦截），待调度方实跑；`RUNS.md` 未预填读数。
- 静态核对：wrapper 共享标记恰好一对、中间只有空行；生成章共享段与 `body.qmd` 字节一致（`md5sum` 相同），wrapper 前后段与 `wrapper-a.qmd` 一致；wrapper 无内部案例编号/方向名/裸章号/手写图表号/`§N` 指代；`wrapper-a` 中 B13/C5 只出现在章首 callout 的“分册与公共源”、选做 1 与验收 L3 边界，§1 与正文主线不出现别册 ID。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 裁决落实 | 七条裁决逐条落进 wrapper、README、CHECKLIST：`observability_review.py` 三模式 + `--keep-service-review`，service-review 9 项检查清单列明；L1/L2 严格离线、真实平台只放 L3；起草交付阶段接线预览与 CI；§1 回链含 A3、A11，保留四组名词映射；按实际输出对齐；零新增图；B13/C5 只在章首 callout、选做 1 与 L3 验收边界点名 |
| 公共复用 | 六阶段走 `common/monitoring-mlops/main.py`；不复制公共检查逻辑；不调用 A12 回归门禁脚本、不调用 A13 `deploy_pipeline.py`；不复制 b13/c05 脚本 |
| 退出码/汇总 | `overall_status` 与 `exit_code_for` 沿用公共口径：0 仅 `ok`，1 `fail`/`ok_with_skip`/`skip`，2 `error`；公共 `main.py` 参数/输入/契约错误走标准错误输出（stderr）`error:` 退 2（无 JSON `status="error"`）；a15 汇总层子阶段返回 2 输出汇总 JSON、汇总前报错只打 `input_error:` |
| service-review 9 项 | 检查清单与 README 表格一致：`trace_ok`、`trace_broken`、`metrics_ok`、`metrics_gappy`、`alerts_default`、`incident_ok`、`incident_bad`、`gate_ok`、`gate_bad`；预期 4 `ok`、5 `fail`；`summary.json` 写在副本目录 |
| 副本语义 | `defects` 副本写 `out/defects/`、`service-review` 副本写 `out/service_review/`，不改公共夹具源；`--keep-service-review` 只在 service-review 生效、缺副本退 2、不覆盖手工改动 |
| 文档—代码接口一致性 | README/RUNS/wrapper 命令形参与 `build_parser()` 逐项对照：`--mode run|defects|service-review`、`--stages`、各阶段参数、`--defects-dir`、`--service-review-dir`、`--keep-service-review`、`--out` |
| 练习断言 | `practice.py` 4 TODO 与 `test_practice.py` 断言一致（11 症状映射、规则缺项、错误预算 0.4/0.6、先回滚/先定位）；`test_a15.py` 不重复练习断言 |
| 边界与数据 | 不新增数据事实/ID/schema/seed；不改 A1–A14 与 A2 数据/读数；不重跑 A2/A12 评测；夹具声明齐全；不断言真实平台结论 |

## 5. 发现与残余风险

- 作者环境未执行命令，残余风险：`ruff format` 可能微调换行；`pytest` 断言需实跑确认；`count_cjk.py` 实测值若超 8,300 需再压 wrapper；公共 `monitoring-mlops` 输出字段若变更，`observability_review.py` 需同步。
- 静态估算字数（待调度方实跑复核，`grep -oP` 粗计）：生成章全文约 8,934 CJK、去代码块/去章首正文约 8,299 CJK（硬上限 8,300）；以 `count_cjk.py` 实跑为准，若超限只压 wrapper（不改 `body.qmd` 共享正文）。
- `book/common/modules.json` 的 `monitoring-mlops.targets.{a,b,c}.pending` 均为 `false`；三册共享段已与 `body.qmd` 同步（md5 一致）。
- 真实 APM/日志/追踪/告警/托管 MLOps/GPU 监控：只给地图与 L3 选做，未运行、未验证。

## 6. 结论

改动口径已在 wrapper、生成章、a15 代码、测试与文档中对齐；作者环境未执行命令，工程门与 render 待调度方实跑并按实际回填 `RUNS.md`；在实跑通过前，不宣称“已通过工程门”。
