# B4 review record

> 状态：第 4 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-b`（见 `RUNS.md`）。

- 日期：2026-12-24
- 范围：`book/track-b/04-feature-platform.qmd`；`book/track-b/assets/images/b04/fig-b4-1-feature-platform-flow-{light,dark}.svg`、`fig-b4-2-point-in-time-join-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b04/`（`data.py`、`registry.py`、`features.py`、`online_store.py`、`consistency.py`、`point_in_time.py`、`metrics.py`、`online_learning.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B4 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`，与 b01/b03 对齐）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch、流处理引擎、特征平台、在线 KV、消息队列、数据库或调度器
- 数据边界：`data.py` 运行时生成合成事件与延迟标签，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 4 章 B4《特征平台与实时特征》的最小可运行教学章：特征平台与特征存储、离线/实时特征、训练-服务一致性与偏差注入、样本时间旅行与 as-of 联结、在线学习/周期批量重训（延迟标签配预测时特征快照），以及构造示例与测试。

## 改动摘要

- 新增 B4 正文：H1 `# 特征平台与实时特征`、轻量章首与折叠读法、§1 真实一天、§2–§7 覆盖特征平台与离线/实时特征/一致性/样本时间旅行/在线学习/最小合成对照/排查、§8 L3 真实特征平台与流处理引擎地图、章末练习/验收/自检/用时/下一章问题；
- 新增 2 对深浅 SVG：`fig-b4-1-feature-platform-flow`、`fig-b4-2-point-in-time-join`；在线学习循环用 Mermaid 放 §5；
- 新增 `b04` 代码：合成事件与延迟标签、特征注册表与定义校验、离线批量与在线增量双路径、内存在线存储（TTL/回退/快照日志）、一致性检查与偏差注入、as-of vs 最新快照联结与泄漏检查、NumPy 在线 SGD 与周期批量重训（延迟标签配预测时快照）、CLI、练习 TODO、测试与文档；
- 公共指标沿用 b03 的只读别名加载（`common_eval_metrics`）复用 `roc_auc_score`；公共包未提供 LogLoss，在 `metrics.py` 本地补充并在 README/正文注明；不改 `code/shiguang/common/evaluation/`。

## 第 1 轮修改（2026-12-24，对应主编审核与试读）

- 正文 `book/track-b/04-feature-platform.qmd`：
  - §2 / §3 表 / §4 / §6：把“朴素联结（全表聚合/最新快照）”统一改为“最新快照联结”，并写明代码实际做法（把样本时点统一推到日志末尾、按日志末尾取最新快照、仍套各自回看窗口）；`leak_check` 描述改为“事件截断到样本时点再算一遍、与 as-of 逐样本比对（不一致条数应为 0）+ 未来事件样本数 + 取值不同格子数”两个信号；图注/alt 与 `fig-b4-2-point-in-time-join-{light,dark}.svg` 同步改为“最新快照联结”。
  - §3 表“时间语义/时区”行不再写“离线按处理时间、线上按事件时间”（与 `features.py` 实做不符），改为离线与线上对事件时间/时区约定不同（如 UTC 与本地时间混用、样本时点整体错移）。
  - §5：周期性重训由“按小时等更短周期”改为与代码一致的“每累积一批已到达标签重训一次（`b04` 每 15 条标签）”；表格更新频率同步；标签延迟段补一句“预测和更新都在标签到达时发生，训练仍用预测时快照”；`online_learning.py` docstring 与 `snapshot_consistency_check` docstring 同步。
  - §6：`skew` 子命令描述改为输出 `baseline` + 三类偏差结果、`details` 各列不一致样例（对应 `main.py` 新增 `details`、`_emit` 同时打印到终端与写文件）；命令块保留；必做 4 补“打印 JSON 并写 `out/*.json`、对照 `summary` 与 `details`”。
  - 章末块：`practice.py` 由 6 个 TODO 收回为 5 个（删 `describe_consistency`，与任务书“5 个 TODO”一致），正文“6 个 TODO / 6 个 skipped”改为 5；选做 1 补“按新定义重算旧快照（特征回填）”具体动作；§2 首次定义特征回填（Backfill），减少正文中孤立出现的“回填”。
- 代码：`main.py`（`_emit` 始终打印并可选写文件；`skew` 新增 `details`）；`practice.py`/`tests/test_practice.py`（5 个 TODO）；`point_in_time.py`（`naive_features`/`leak_check`/`compare_feature_auc` docstring 与措辞改为“最新快照联结”）；`online_learning.py`（注释与 docstring 明确 `update_count` 与 periodic 节奏）；`online_store.py` 未改。
- 图片：`fig-b4-2-point-in-time-join-{light,dark}.svg` 标题/desc/正文改为“最新快照联结（样本时点推到日志末尾）”，去除“全表聚合/包含 T 之后的 2 个未来事件”等与代码不符的表述。
- 文档：`README.md`（§1 目录、§4 预期输出改为实跑口径并标注 `skew details` 待复跑、§5 运行状态）；`CHECKLIST.md`（实跑项与待复跑项分开）；`REPORT.md`（读数回填为实跑值）；`RUNS.md` 保持本机实跑记录，补第 1 轮修改待复跑说明。
- 公共指标复用、一致性检查范围（不含 PSI/漂移/告警）、图数量（2 对 SVG + 1 Mermaid）、数据边界均未改。

## 第 2 轮修改（2026-12-24，对应主编审核与试读）

- 正文 `book/track-b/04-feature-platform.qmd`：
  - §5：把“预测和更新虽都在标签到达时发生”改为“预测在样本时点 T 发生；模型更新在标签到达之后发生；训练使用预测时快照”；§5 首段补 SGD 半句解释（每来一条带标签样本按梯度更新一步；回链基础册第 30 章，不要求先懂）；§5 风险段补“影子/灰度”白话（灰度=先放小流量；影子=并行跑不影响线上结果）。
  - §2：首次出现处补“事件时间（Event Time，事件实际发生的时刻）”“处理时间（Processing Time，系统收到并处理该事件的时刻）”一句话定义与例子。
  - §6：`online_store.py` 处补 KV 白话（Key-Value 键值存储）；`skew` 描述补 `fixed`（回到无偏差的复验）行；`online_learning.py` 段补 `update_count` 解释（720 样本中 60 条标签晚于最后样本时点才到、未用于更新，剩 660；周期 44=660/15）。
  - 章末块：练习说明列出 5 个自选 TODO 函数名与“不做时 5 skipped 是预期结果”；必做 4 改为核对 `summary.fixed` 回到 1.0。
- 代码：`main.py`（`skew` 增 `fixed` 复验行；`_emit` 保持打印+写文件）；`online_learning.py`（`run_online_learning` docstring 改为“预测前先用当时已到达的标签更新模型；预测只用当前模型和预测时快照，标签到达后才用于更新”）；`out/skew.json` 旧产物标记过期提示（请重跑 `python main.py skew` 生成含 `fixed`/`details` 的新文件；`out/` 不入 git；本机无执行环境未能重跑）。
- 文档：`README.md`（§4 `skew` 补 `fixed`/`details` 说明与重跑提示；§4 `online` 补 660/44 由来说明；§4 `pytest` 初稿 13 passed、6 skipped vs 第 1 轮后 13 passed、5 skipped 待复跑；§5 实跑改写为“本机已实跑”，不再用内部角色名）；`CHECKLIST.md`（标题与条目改为“本机实跑/待本机复跑”，初稿 6 skipped 与第 1 轮后 5 skipped 分开）；`RUNS.md`（标题改为“本机实跑”，补 660/44 解释与 `skew fixed` 待重跑说明）；`REPORT.md`（“调度方”改“本机”，补 `fixed` 与 660/44 解释）；`review-record.md`（状态与第 2 轮记录）。

## 未验证项（待本机实跑）

- 第 1–2 轮修改后：依次运行 `python main.py check`、`python main.py platform`、`python main.py skew`、`python main.py pit`、`python main.py online`（`skew` 新增 `details` 与 `fixed`，`out/skew.json` 需重跑生成）、`pytest`（预期 13 passed、5 skipped）、`ruff check .`、`ruff format --check .`、`compileall -q .`；
- `quarto render book/track-b` 与浏览器深浅图/Mermaid 目检；macOS/Linux/CI；
- 正文 CJK 字数用 `scripts/count_cjk.py` 复核（初稿实跑 8220，第 1–2 轮后需复测，上限 8,300）。
