# A15 自检清单

> 测试夹具，不是数据集；不用于业务读数/不作为案例数据引用。SLO/阈值/窗口/分桶为示例参数，不是承诺、不是实测、不是平台事故/读数。
> 写作环境未执行命令（工具权限拦截）；以下实跑项留待调度方实跑后勾选，未勾选前一律视为未验证。

## 裁决落实

- [x] 裁决 1（薄封装与脚本名）：`code/shiguang/track-a/a15/observability_review.py` 单脚本承担 `--mode run` 六阶段、`--mode defects`、`--mode service-review` 9 项检查（`trace_ok`、`trace_broken`、`metrics_ok`、`metrics_gappy`、`alerts_default`、`incident_ok`、`incident_bad`、`gate_ok`、`gate_bad`）+ `--keep-service-review`；`practice.py` 4 个 TODO；不复制 b13/c05 脚本、不调用 A12 脚本；正文与 README 写明“badcase 按 A12 回流、再发布走 A13 发布门、降级/量化版本先过 A14 与 A12 回归门”的分工。
- [x] 裁决 2（L1/L2 严格离线）：L1/L2 与练习仅 CPU-only、离线、Python 3.12 标准库，无 GPU/Docker/API key/云/数据库；真实 APM、日志、追踪、告警、托管 MLOps、GPU 监控只在 §11 L3 地图与 L3 选做/挑战，标“未验证、可跳过、不纳入统一验收、不影响 A16 及后续”。
- [x] 裁决 3（预览与 CI 接线）：起草交付阶段在 `book/track-a/_quarto.yml` 的 `chapters` 加 `15-monitoring-mlops.qmd`，在 `.github/workflows/track-a.yml` 加 `a15` 依赖安装与离线循环；未动 `_quarto-publish.yml`、`book/track-a/index.qmd`、主 `book/_quarto.yml`、`published.txt`，不发布。
- [x] 裁决 4（§1 上游回链）：§1 按名称回链 A2 检索、A3 工具调用、A5 `request_id` 与 `/healthz`、A10 成本与 P50/P95、A11 数据卡、A12 评测协议与复现清单、A13 发布门禁/回滚清单/请求日志、A14 基线与降级阶梯；只按名称，不引读数、不新增数据事实；收束句保留两层口径说明与四组名词映射（上线部署章=A13、上一章=A14、数据管道章=A11、评测协议/回归门=A12）。
- [x] 裁决 5（实际输出对齐）：必做 3/4/6 写全 `trace` 缺陷 `failed` 项（含 `reversed_time`、`parent_child_time_order`）、`drift` 缺标签与小样本顶层 `ok_with_skip`、错误预算用 `alerts` 的 `slo_observations`、默认 `alerts` 两条 `firing`（一条通知、一条静默去重）+ 一条 `skip`；公共 `body.qmd` 已在修改轮按审核意见同步，三册共享段一致。
- [x] 裁决 6（零新增图）：复用共享 body 的 3 张 Mermaid 与 10 张表；未建 `book/track-a/assets/images/a15/`，未新增 SVG 或动画。
- [x] 裁决 7（B13/C5 同源表述）：B13/C5 只在章首折叠 callout 的“分册与公共源”、选做 1 与验收 L3 边界按 ID 点名；§1 不出现别册 ID、方向名、裸章号、手写图表号。

## 正文与结构

- [x] wrapper `book/common/monitoring-mlops/wrapper-a.qmd`：YAML `crossref`、H1 `# 监控与 MLOps`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、共享标记恰好一对且中间只空行、章末 `## 本章练习与验收 {.unnumbered}`
- [x] 生成章 `book/track-a/15-monitoring-mlops.qmd`：共享段与 `body.qmd` 字节一致（md5 一致）；wrapper 前后段与 `wrapper-a.qmd` 一致
- [x] 三概念簇沿用公共源（可观测性；告警、SLO 与回滚/事故响应；漂移、质量监控与 MLOps 复现闭环），wrapper 不另加；§1 不计簇，L3 不计簇
- [x] 两层退出码口径在正文、README、RUNS 写清：公共 `main.py` 正常/失败输出 JSON `status` 退 0/1，参数/输入/契约错误走标准错误输出（stderr）`error:` 退 2（无 JSON `status="error"`）；`observability_review.py` 汇总层 `error` 退 2，子阶段返回 2 输出汇总 JSON、汇总前报错只打 `input_error:`
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`book/track-a/index.qmd`、`published.txt`、`docs/case-shiguang.md`

## 代码与文档

- [x] `code/shiguang/track-a/a15/`：`observability_review.py`、`practice.py`、`tests/test_a15.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；不建 `fixtures/`
- [x] 依赖：`requirements.txt` 只锁 `pytest==9.2.0`、`ruff==0.17.1`（与 A13/A14 同批）；不引入第三方运行时依赖
- [x] 公共包复用：六阶段走 `common/monitoring-mlops/main.py`；检查逻辑仍在公共包；按审核意见只同步了公共 `body.qmd` 的文字澄清与夹具声明用词，检查逻辑、字段与阈值未改
- [x] 缺陷/服务演练副本只写 `out/defects/`、`out/service_review/`，不改公共夹具源；`--keep-service-review` 复用且不覆盖手工改动；不能与 `--mode run` 混用
- [x] 练习断言只在 `tests/test_practice.py`（4 条），`test_a15.py` 不重复练习断言

## 实跑与工程门（待调度方实跑）

- [ ] `python scripts/build_track_common.py --check` 0 diff（`book/common/modules.json` 的 `monitoring-mlops.targets.a.pending` 已为 `false`）
- [ ] `python scripts/check_track_common.py`、`python scripts/check_merged_numbering.py`
- [ ] `python -m pytest -q`（预期 `test_a15.py` 14 条 + `test_practice.py` 4 条；practice 未实现时 4 条 skip）
- [ ] `python -m ruff check .` / `python -m ruff format --check .` / `python -m compileall -q .`
- [ ] `observability_review.py --mode run` / `--mode run --stages trace,metrics,gate,incident` / `--mode defects` / `--mode service-review` / `--keep-service-review`
- [ ] `python scripts/count_cjk.py book/track-a/15-monitoring-mlops.qmd`（去代码块、去章首正文 ≤ 8,300）
- [ ] `quarto render book/track-a` 与 Mermaid 目检

## 未验证 / 已知项

- 远端 CI（`track-a.yml`）、macOS/Linux、干净环境重装：未验证。
- 真实 APM/日志/追踪/告警/托管 MLOps/GPU 监控：只给 L3 地图与 L3 选做，未运行/未验证。
- 公共 `body.qmd` 已按审核意见更新，B13/C5 共享段随 `build_track_common.py` 口径同步；文字改动不影响公共检查逻辑。
