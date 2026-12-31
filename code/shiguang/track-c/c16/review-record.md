# C16 AI 生成代码审查记录（review-record）

> **数据声明**：测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不用于业务读数；不进入案例圣经。`concepts`/`scenarios`/`expression` 是构造记录校验器（`not_real_interview: true`）；全部不是真实面试、招聘材料、面试记录、录用结论或法律意见。**未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。**

- 范围：方向 C 第 16 章 C16《面试：本方向八股与业务场景》参考实现 `code/shiguang/track-c/c16/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示本方向核心概念追问五段检查、业务场景题七步检查、领域表达与模拟回答检查、三阶段汇总与内置断言；所有输入为静态构造夹具。
- 产出：`interview_c.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（`contract.json` 规则文件与 3 对正常/缺陷夹具，共 7 个文件）、`tests/test_c16.py`、`tests/test_practice.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore；图片 `book/track-c/assets/images/c16/` 2 对浅/深 SVG。

## 我查了什么

- 正确性（静态审查）：
  - `concepts`：`question_id` 前缀 `TQ` 且不重复；必填 `topic`/`question`/`one_line_conclusion`/`mechanism_example`/`training_landing`/`pitfall`/`boundary`/`source_ref`/`status`；`topic` 须在七类编码内；`status` 二值，`unverified` 缺 `unverified_note` 记 `unverified_without_note`，有说明记 `skip`；六段文本命中过度声称词记 `overclaim_marker:<词>`。
  - `scenarios`：`scenario_id` 前缀 `SC`；必填 `scenario_type`/`goal`/`constraints`/`metric_definition`/`baseline`/`data_split`/`plan`/`evaluation`/`guardrail`/`risks`/`boundary`/`status`；`scenario_type` 须在六类编码内；过度声称与 `unverified` 规则同上。
  - `expression`：`answer_id` 前缀 `AN`；必填 `ref`/`steps`/`conclusion`/`mechanism_or_evidence`/`source_ref`/`limitation`/`unverified`/`status`；`ref` 须 `TQ`/`SC` 开头；`steps` 至少 4 步、步骤枚举合法、含 `conclusion`/`mechanism`/`boundary`；红线词记 `redline_marker:<词>`，否则查过度声称词记 `overclaim_marker:<词>`；`unverified` 缺说明记 `unverified_without_note`，有说明记 `skip`。
  - `summary`/`check`：合并规则 `fail` 优先、其次 `ok_with_skip`、否则 `ok`；`check` 5 组断言覆盖三段规则、异常分支与声明；参数解析器错误输出 `error:` 并退 2。
- 边界：缺参、未知子命令、缺失文件、非法 JSON、缺 `_notice`、规则文件缺失或非法 → `error:` + 退 2；业务校验缺陷 → `fail` + 退 1；`ok_with_skip` → 退 1。
- 安全与数据：无网络、无 GPU、无真实面试/招聘数据、无密钥；夹具全部构造、ID 泛化（`TQ`/`SC`/`AN`），无真实主机名/账号/模型名/价格/公司/薪资；合规只写流程与检查项并声明不构成法律意见；未访问服务器、未使用 GPU、未使用任何 GPU 资源、未改动 GPU 资源表；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单或派生包。
- 已知实现简化：校验器只查字段格式与状态规则，不判断答案好坏；`ref` 存在性与步骤覆盖由练习 `align_answers` 校验（默认不校验，练习 TODO 未实现时仍不校验），单阶段不判 `ref_not_found`；`contract.json` 的 `example_params.max_answer_seconds` 仅作示例声明；`make_figures.py` 的 SVG 为手写模板，未运行目检；`practice.py` 的 `combine_status` 约定空列表/未知状态抛 `ValueError`，而参考实现 `interview_c.combine_status` 对空列表返回 `ok`、不校验未知状态——两者差异已在 `practice.py` docstring 注明，练习按约定写。

## 我跑了什么

本文件撰写环境无执行权限；核心命令读数由调度方实跑回填（`concepts` 7、`scenarios` 6、`expression` 5、`summary` 18、`check` 5 组断言通过），工程门与其余项**待调度方实跑**后回填（未写成“已通过”）：

- `python main.py concepts|scenarios|expression --fixture ...`（正常与缺陷夹具）
- `python main.py summary --concepts ... --scenarios ... --expression ...`
- `python main.py check`、`python main.py figures`
- `python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`
- `quarto render book/track-c`（本地预览）

## 结论与残余风险

- 结论：静态结构、字段契约与正文口径已一致；实跑项待调度方回填，不得当作通过。
- 残余风险：真实运行输出待回填；正文与夹具中的缺陷项列表需以本机输出核对；SVG 未目检双主题可读性。
- 第 1 轮审核修改：正文 §2 显存示例改为“先看模型状态是否放得下，放得下再调微批/序列长度压激活，放不下改切法/精度/方法”，问题域表“分布式与显存”行改为“ZeRO 分片、数据并行与 TP 怎么搭配 / ZeRO 在数据并行组内分片，可与 TP/PP 组合”；同步改 `fixtures/concepts_ok.json`（`TQ0001` 的结论、落点、坑）、`fixtures/expression_ok.json`（`AN0001` 的结论）、`fixtures/scenarios_ok.json`（`SC0001` 的 `plan`）与 SVG 六类场景文案；已复核三份夹具 JSON 为合法 JSON、无过度声称/红线词。
- 第 2 轮试读修改：正文补 @tbl-c16-1 前读法提示、微批/TP/PP/LoRA/KL 约束最短解释、两处术语表说明、§3 七步每步输出与先问理由、§5 自评标准、§6 venv/缺陷夹具命令指向/退出码与 `align_answers` 说明/片段顺序差异、§7 处置改“至少 4 步”、§8 ATS 回链句、必做 2/3 回链章与回查提示、L2 章名口径、用时另计、恢复两句删减；夹具 `concepts_ok.json`/`expression_ok.json`/`scenarios_ok.json` 补 TP/PP/LoRA/主权重/3D 并行说明；`practice.py` TODO 5 注明练习约定与参考实现差异；`RUNS.md`/`CHECKLIST.md`/`review-record.md` 按调度方回填核心命令读数、工程门标“待调度方实跑”；README 目录树补 `_count.py`（临时字数统计辅助，可删除）。
- 收尾轮（2026-12-29）：第 2、3 轮主编与读者复核均「通过」（第 3 轮仅列 3 条 P2，已改：L87 七步输出补“监控告警”、L178 退出码改为“0 成功，1 未通过（`fail` 或 `ok_with_skip`），2 输入错误”、`concepts_ok.json` `training_landing` 删重复“回链 C7”）；新建 `review-record/c16.md`（结论、各轮问题与落实、G1–G8、字数、未验证项、发布差距）；`GLOSSARY.md` 与 `book/track-c/_quarto.yml:26`/`index.qmd:23` 已就绪；`_count.py` 仍留目录（README 已注明可删，沙箱未允许删除）；未 commit、未发布。
