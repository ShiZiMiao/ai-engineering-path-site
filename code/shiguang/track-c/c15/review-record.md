# C15 AI 生成代码审查记录（review-record）

> **数据声明**：测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经。`bullets`/`star`/`followups` 是构造记录校验器（`not_real_hiring: true`）；全部不是真实简历、招聘材料、面试记录、录用结论或法律意见。**未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。**

- 日期：2026-12-29
- 范围：方向 C 第 15 章 C15《简历与项目讲述》参考实现 `code/shiguang/track-c/c15/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示简历项目条目与量化四件套检查、STAR 讲述检查、常见追问与证据对齐检查、三阶段汇总与内置断言；所有输入为静态构造夹具。
- 产出：`resume_checks.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（`contract.json` 规则文件与 3 对正常/缺陷夹具，共 7 个文件）、`artifacts/`（7 份构造示例工件）、`tests/test_c15.py`、`tests/test_practice.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore；图片 `book/track-c/assets/images/c15/` 2 对浅/深 SVG。

## 我查了什么

- 正确性（静态审查）：
  - `bullets`：`bullet_id` 前缀 `CR` 且不重复；必填 `project`/`role`/`scope`/`action`/`result`/`baseline`/`metric_definition`/`window`/`evidence`/`limitation`；`evidence` 非空且每项有 `artifact`/`locator`；`status` 二值，`unverified` 缺 `unverified_note` 记 `unverified_without_note`，有说明记 `skip`；`role_basis` 与 `repro_level` 若填须在允许值内；`role` 命中夸大词记 `role_overclaim`；`project`/`action`/`result`/`scope`/`limitation` 命中过度声称词记 `overclaim_term:<词>`；不因缺区间判 `fail`（区间不设字段）。
  - `star`：`star_id` 前缀 `CS`；S/T/A/R 与 `limitation`/`role`/`can_say`/`cannot_say`/`unverified`/`short_conclusion`/`long_conclusion`/`project_ref` 必填；`short_version_consistent` 不为 `True` 或两版结论文本不一致记 `short_version_mismatch`；`learning` 不检查（`check` 中断言带 `learning` 仍 `ok`）。
  - `followups`：`followup_id` 前缀 `CF`；`bullet_ref` 须 `CR` 开头；`category` 须在九类编码内；必填 `question`/`answer`/`evidence`/`limitation`/`status`；`unverified` 缺说明记 `unverified_without_note`，有说明记 `skip`；过度声称词检查 `question`/`answer`。
  - `summary`/`check`：合并规则 `fail` 优先、其次 `ok_with_skip`、否则 `ok`；`check` 5 组断言覆盖段规则、异常分支与声明；参数解析器错误输出 `error:` 并退 2。
- 边界：缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法 → `error:` + 退 2；业务校验缺陷 → `fail` + 退 1；`ok_with_skip` → 退 1。
- 安全与数据：无网络、无 GPU、无真实简历/招聘/面试数据、无密钥；夹具全部构造、ID 泛化（`CR`/`CS`/`CF`），无真实主机名/账号/模型名/价格/公司/薪资；合规工件只写流程与检查项并声明不构成法律意见；未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。
- 已知实现简化：校验器只查字段格式与状态规则，不校验工件文件是否存在，也不做语义判断；`followups_ok.json` 九类追问覆盖九类编码；`contract.json` 的 `example_params`（`window_days`、`star_minutes`、`short_version_minutes`）仅作示例声明，校验不读取时间窗数值；`make_figures.py` 的 SVG 为手写模板，未运行目检。

## 我跑了什么

本机无法执行 `python`/`pytest`/`ruff`/`compileall`/`figures`/`quarto render`（命令执行未授权），以下均为**未运行**，待调度方按 README 实跑后回填：

- `python main.py bullets|star|followups --fixture ...`（正常与缺陷夹具）
- `python main.py summary --resume ... --star ... --followups ...`
- `python main.py check`、`python main.py figures`
- `python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`
- `quarto render book/track-c`（本地预览）

代码经人工逐行静态审查（对照任务书 §6.1 CLI 与输出口径、夹具字段与断言逻辑），实际运行结果待调度方补跑后回填；不写成“已通过”。

## 发现与残余风险

- 待实跑确认：`check` 5 组断言与夹具预期状态尚未经实跑确认；`resume_bad.json` 需同时覆盖 `missing_baseline`、`missing_metric_definition`、`missing_window`、`missing_evidence`、`missing_artifact_or_locator`、`role_overclaim`、`overclaim_term`、`unverified_without_note`、`invalid_status`；`star_bad.json` 需覆盖 `missing_task`、`missing_limitation`、`missing_evidence`、`missing_artifact_or_locator`、`short_version_mismatch`、`role_overclaim`、`overclaim_term`、`unverified_without_note`；`followups_bad.json` 需覆盖 `invalid_category`、`invalid_bullet_ref`、`missing_question`、`missing_answer`、`missing_limitation`、`missing_artifact_or_locator`、`overclaim_term`、`unverified_without_note`、`invalid_status`。
- 4 个 SVG 为手写产物，未做双主题目检与浏览器渲染；`make_figures.py` 重生成待实跑后与落盘 SVG 比对。
- 真实投递、面试与 ATS 流程均未验证（L3 地图）。

## 收尾登记（2026-12-29）

- `book/track-c/_quarto.yml` 追加 `- 15-resume-project-story.qmd`；`book/track-c/index.qmd` 追加 C15 入口（本地预览用，未改主 `book/_quarto.yml`、未改 `_quarto-publish.yml`、未发布、未写 `published.txt`）。
- `GLOSSARY.md`：同名词条（简历项目条目、量化写法、角色边界、STAR、常见追问、证据对齐、未验证说明、过度声称、红线）只补 C15 口径注记、不改 A20/B16 原义；新增“算力前提”条目并引附录五第 4 节；补 C15 说明块（`CR`/`CS`/`CF`、`resume_checks.py`、离线 CPU、`not_real_hiring: true`、不写内部案例编号）。
- 运行命令与工程门仍待调度方实跑后回填；本文件与 `RUNS.md` 不写成“已通过”。
