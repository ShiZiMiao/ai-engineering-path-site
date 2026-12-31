# C14 AI 生成代码审查记录（review-record）

> **数据声明**：测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经。`readiness`/`retro`/`evidence`/`portfolio` 是构造记录校验器（`not_real_launch: true`）；全部不是真实上线记录、真实项目、真实招聘结论或法律意见。**未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。**

- 日期：2026-12-28
- 范围：方向 C 第 14 章 C14《上线、复盘与作品集》参考实现 `code/shiguang/track-c/c14/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示上线清单检查（六类接口行、`release` 块、状态与证据位置）、上线复盘与行动项闭环检查、结论/证据链检查（块工件、字段位置、限定、过度声称）、作品集四入口与项目故事检查、四阶段汇总与内置断言；所有输入为静态构造夹具。
- 产出：`launch_review.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（`contract.json` 规则文件与 4 对正常/缺陷夹具，共 9 个文件）、`artifacts/`（`constructor_report.md`、`constructor_retro.md`、`demo_notes.md`）、`tests/test_c14.py`、`tests/test_practice.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore；图片 `book/track-c/assets/images/c14/` 2 对浅/深 SVG。

## 我查了什么

- 正确性（静态审查）：
  - `readiness`：六类 `category` 取自规则文件且六类齐全，未知类别记 `invalid_category`，缺类记 `missing_category_<cat>`；`done` 必须有可读 `evidence` 且每个分号/逗号分段都含 `#` 两侧非空（`evidence_without_locator`）；`pending` 记 `pending_not_closed`；`na` 有 `reason` 记 `skip`、无原因记 `na_without_reason`；`release` 必填 `target_checkpoint`/`previous_checkpoint`/`model_version`/`config_id`/`seed`/`window_days`，`seed` 非整数记 `release_invalid_seed`，`window_days` 非正整数记 `release_invalid_window_days`；合规项 `kind` 非 `process_check` 记 `compliance_not_process_check`；前缀 `LR`；重复 ID 记 `duplicate_item_id`。
  - `retro`：`retro_id` 前缀 `RT`，`retro_date` ISO 日期非法退 2；`conclusion`/`limitation`/`next_step` 必填；回滚 checkpoint 与目标相同记 `rollback_same_as_target`；行动项 `RT` 前缀、`owner`/`due`/`verification`/`status` 必填，`closed` 缺验证记 `closed_without_verification`，`due` 非法日期退 2、早于复盘日记 `due_before_retro_date`、超示例窗口 `due_exceeds_example_window`（`due_max_days=14`）；`action_items` 为空记 `missing_action_items`。
  - `evidence`：`claim_id` 前缀 `EC` 且不重复；必填字段逐项检查；`evidence` 非空列表且每项有 `artifact`/`locator`；`status` 三值，`unverified` 须有 `unverified_note` 并记 `skip`；`claim`/`can_say` 命中规则文件过度声称词记 `overclaim_term:<词>`。
  - `portfolio`：四入口固定 `repo`/`report`/`article`/`demo`，缺入口 `missing_slot`、未知 `unknown_slot`、重复 `duplicate_slot`；每条有 `path`/`answers_question`/`evidence`（含字段位置）；`repo` 与 `demo` 必须有 `run_steps`（`missing_local_run_steps`）；`project_category` 必须在允许的四个类别内；`run_steps`/`answers_question` 与项目故事六段、`can_say` 命中过度声称词记 `overclaim_term:<词>`；项目故事六段与三栏边界必填。
  - `summary`/`check`：合并规则 `fail` 优先、其次 `ok_with_skip`、否则 `ok`；`check` 5 组断言覆盖正常/跳过/缺陷/合规 kind、复盘缺陷、证据链过度声称与缺陷、作品集缺陷、`summary` 汇总；参数解析器错误输出 `error:` 并退 2。
- 边界：缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法、日期格式非法 → `error:` + 退 2；业务校验缺陷 → `fail` + 退 1；`ok_with_skip` → 退 1。
- 安全与数据：无网络、无 GPU、无真实模型/上线/招聘数据、无密钥；夹具全部构造、ID 泛化（`LR`/`RT`/`EC`/`PF`），无真实主机名/账号/模型名/价格/公司/薪资；合规项只写流程与检查项并声明不构成法律意见；未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。
- 已知实现简化：`readiness` 不校验工件文件是否真实存在（参与者只传记录 JSON）；`retro` 只按示例窗口检查行动项期限、不建模真实组织流程；`evidence`/`portfolio` 的过度声称检查按规则文件词表做子串匹配，不做语义判断；`portfolio` 的 `project_category` 只作清单校验，不验证项目真实完成情况；`make_figures.py` 的 SVG 为手写模板，尚未运行目检。

## 我跑了什么

本机无法执行 `python`/`pytest`/`ruff`/`compileall`/`figures`/`quarto render`（命令执行未授权），以下均为**未运行**，待调度方按 README 实跑后回填：

- `python main.py readiness|retro|evidence|portfolio --fixture ...`（正常与缺陷夹具）
- `python main.py summary --readiness ... --retro ... --evidence ... --portfolio ...`
- `python main.py check`、`python main.py figures`
- `python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`
- `quarto render book/track-c`（本地预览）

代码经人工逐行静态审查（对照任务书 §6.1 CLI 与输出口径、夹具字段与断言逻辑），实际运行结果待调度方补跑后回填；不写成“已通过”。

## 发现与残余风险

- 待实跑确认：`check` 5 组断言与夹具预期状态尚未经实跑确认；`readiness_bad.json` 需要同时覆盖 `done_without_evidence`、`na_without_reason`、`pending_not_closed`、`evidence_without_locator`、`missing_category_compliance`、`release_missing:previous_checkpoint`、`release_invalid_seed`；`retro_bad.json` 需要覆盖 `closed_without_verification`、`missing_conclusion`、`missing_limitation`、`missing_owner`、`missing_verification`、`invalid_status`、`rollback_same_as_target`、`due_exceeds_example_window`；`evidence_bad.json` 需要覆盖 `missing_artifact_or_locator`、`missing_limitation`、`overclaim_term`、`unverified_without_note`、`invalid_status`、`duplicate_claim_id`；`portfolio_bad.json` 需要覆盖 `missing_slot`、`unknown_slot`、`missing_path`、`missing_local_run_steps`、`project_category_not_allowed`、`overclaim_term`、`missing_approach_tradeoff`。
- 4 个 SVG 为手写产物，未做双主题目检与浏览器渲染；`make_figures.py` 重生成待实跑后与落盘 SVG 比对。
- 真实模型上线、实验追踪与模型注册、代码托管、演示托管、招聘平台均未验证（L3 地图）。

## 审稿后小修（2026-12-28）

- 正文：@tbl-c14-2 `release` 行改为“本次上线目标与上一版 checkpoint；`readiness` 只检查两者必填，不做同值校验”；`status` 行改为“四个阶段（`readiness`/`retro`/`evidence`/`portfolio`）与 `summary` 一致”；§3 删去未定义术语“固定差异窗”，改为“`window` 只作示例字符串记录，不在校验范围”，并补 `missing_verification`；§1 精简 13 章交付物列表；§2/§6 将“契约”改称“规则文件（`fixtures/contract.json`）”，首次出现给出解释；§4 补证据链五环内容与夹具 `artifact`/`locator` 写法说明；§6 补 `python -m pip install -r requirements.txt` 安装步骤与 L2 未完成口径；§5 与必做 6 明确作品集 `artifacts/` 路径与交 C15 接口四项；§8 L3 表补 6 类平台官方入口链接（招聘行标待核实）。
- 代码与夹具：新增 `artifacts/constructor_report.md`、`constructor_retro.md`、`demo_notes.md`；`portfolio_ok.json` 三条路径改指向 `artifacts/`；`launch_review.py`/`main.py`/README/CHECKLIST 的“契约”改称“规则文件”；`make_figures.py` 与 2 个浅/深 SVG 修正“区于事故复盘”为“区别于事故复盘”、同步文案。
- 以上改动均静态审查；运行命令与工程门仍待调度方实跑。

## 收尾轮（2026-12-28，评审收敛后）

- 审核结果：主编审核与读者试读结论均为「通过」（`pipeline/rounds/c14/r2-chief.md`、`r2-reader.md`）；第 2 轮仍留若干 P2 与 1 条 P1（`_locator_ok` 不认中文分号、`evidence_ok.json` 的 `locator` 写法与正文不一致），本轮逐条补齐：
  - 代码：`launch_review.py` 的 `_locator_ok` 补 `.replace("；", ",")`，中文分号/逗号按多段校验；`tests/test_c14.py` 补 `a.md#x；b.json#y`、`a.md#x，b.json#y`、`a.md#x；b.json`（应拦）断言；`evidence_ok.json`/`evidence_bad.json` 的 `locator` 统一为不带 `#` 的字段名（`frozen`、`latency_p50`、`reproduction_status`、`seed`、`version`）；`tests/test_c14.py` 对应位置同步。
  - 正文：章首层级补 §7；§1 补各章交付物紧凑回链与“成本基线、教师输出条款边界、Reward Hacking 审计、事故记录”名称；§2 补校验器只查格式不查文件、`release` 块解释、六条清单项“1 个或多个证据”、§4 明确 `artifact`+`locator` 用 `#` 拼接的写法规则；§5 四入口改“第 36 章基础上扩展为四入口（复现清单内容并入仓库与报告）”、补 `artifacts/` 非存在性校验与项目类别来源；§6 限定参数口径（`figures --out` 可选）并补 `python main.py figures`；必做 3 改 `pytest`/`ruff` 口径、必做 6 补 `Copy-Item`/`cp` 命令；练习开头同步参数口径。
  - 文档：README 的 `retro` 失败码补 `missing_verification`、参数口径、证据链字段说明；CHECKLIST 参数口径；`GLOSSARY.md` C14 注记改“规则文件错误”、参数口径、作品集四入口补第 36 章关系与 A19 口径注记；review-record 失败码补 `missing_verification`。
- 本轮未改 `book/track-c/_quarto.yml`、`index.qmd`、`GLOSSARY.md` 既有 C14 条目之外的结构；未改 `_quarto-publish.yml` 与 `published.txt`。

## 收尾自检（起草轮）

- 正文未出现内部清单编号、内部案例编号与派生计数（静态检查）。
- 夹具包可独立运行尚待调度方实跑确认；正文/README/RUNS 已如实写“未运行”。
- 项目点名（P2/P3/P5-C/P6）只作项目类别，不附读数、不写已上线、不写就业承诺。
