# B10 AI 代码审查记录（review record）

> 合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
> 写作环境未实跑命令；以下为静态审查记录，工程门结果请调度方复跑后回填 `RUNS.md`。

## 意图

- 为方向 B 第 10 章（B10）《业务指标与实验体系》提供一套可离线复跑的最小指标与实验治理教学代码：`b10` 合成夹具、口径校验与指标树、看板汇总、描述性拆解、长期观察与 holdout、实验登记治理、最小实验报告与练习。
- 守住边界：不重做上一章的分流/检验，不做真实平台，不把描述性拆解写成因果，不把合成读数当平台结论。

## 改动（审查范围）

- `book/track-b/10-business-metrics-experiment.qmd`（正文 §1–§10 与章末块）
- `book/track-b/assets/images/b10/` 两对深浅 SVG
- `code/shiguang/track-b/b10/`：`data.py`、`catalog.py`、`dashboard.py`、`attribution.py`、`longterm.py`、`governance.py`、`report.py`、`metrics.py`、`main.py`、`practice.py`、`tests/test_b10.py`、`tests/test_practice.py`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、本文件

## 我跑了什么

- **未跑任何命令**：写作环境没有执行权限，`python main.py check/tree/dashboard/attribution/longterm/governance/report`、`pytest`、`ruff`、`compileall`、`quarto render` 均未实际执行；`RUNS.md` 中相应行均标“未跑”。
- 仅做了只读的文本检查：用 `grep`/`sed`/`Read` 核对跨文件字段名、标签引用、空白行与字数粗算（正文去章首约 8,300 含 mermaid 中文，去代码块约 8,260，以 `scripts/count_cjk.py` 为准）。
- 手算核对了 §3 乘法树小算例：100×10%×100=1000、120×9%×110=1188，三项贡献 +200/−120/+108=188。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 数据与边界 | `GEN_SEED=10101`、前缀 `XM`/`XD`/`XH`/`XP` 恰为该 4 个且与已登记及 `XU`/`XR`/`XO` 不交；标“合成夹具，不是数据集” | 通过（静态阅读；测试断言待实跑） |
| 口径校验 | 必填字段、比率/比率类分母、窗口/去重/回看窗口、`(key, version)` 唯一、唯一前缀 | 通过（静态阅读） |
| 指标树 | 教学抽象结构；干净窗口内乘法树一致、容差有界；v2 窗口按 `eligible_users_strict` 取流量 | 通过（静态阅读） |
| 看板 | Wilson 只读调用公共包；分母按口径版本取；`not_comparable`/`data_gap`/`denominator_shift` 只在干净日查、缺口日清基线；切片下限 | 通过（静态阅读） |
| 描述性拆解 | 分子/分母与结构/层内贡献精确加总、乘法树还原、前置不通过拒绝、不是因果；分母按版本取 | 通过（静态阅读） |
| 长期观察 | `pending`/`stable`/`decayed` 判定、holdout、观察 vs 实验三类对照；所有 case 带 `caliber_versions_in_window`；跨口径窗口标不可比 | 通过（静态阅读） |
| 治理 | `conflicts`/`quota_exceeded`/`invalid_transitions`/`missing_reports`/`overdue_unarchived`/`long_term_actions`；正文与 README 用实际键名 | 通过（静态阅读） |
| 报告与决策状态 | 5 个枚举不改名、不输出 `ship`、`long_term_status` 独立、衰减样例不改 `decision_state`；主指标卡按窗口版本选，`caliber_consistent` 只在一致时为 true | 通过（静态阅读） |
| 正文渲染结构 | fenced div 与前后段落之间有空行；相邻段落不粘连 | 通过（静态阅读） |
| 工程门 | pytest/ruff/format/compileall/quarto | 未跑（未验证） |

## 发现

- 第 1 轮试读发现：报告固定结构与 `report` 输出字段对不上；XP0001/XP0002 跨口径改版未标不可比；治理输出无长期衰减行动项；L3 无链接；缺口日误报 `denominator_shift`；拆解符号与算例缺失；五类原因三处口径不一。均已修，见下方“第 1 轮”与“第 2 轮”。
- 第 2 轮主编/试读发现：`@fig-b10-1` fenced div 与上一段之间缺空行；“模块分工”与上一段粘连；v2 分母 `eligible_users_strict` 未落地；治理文档用单数 marker 而代码返回复数键名；章首前置多写第 34 章；`GLOSSARY.md` 五类原因与正文不一致；`review-record.md` 缺 §2.10 结构；`report` 固定取 v1 卡导致纯 v2 窗口误称一致；L3 点名了具体工具且缺 NumPy 链接；README 说所有 case 带 `caliber_versions_in_window` 但提前返回的 case 没有；`RUNS.md`/`REPORT.md`/`CHECKLIST.md` 使用了内部状态措辞而非读者可懂的状态说明。均已修，见下方“第 2 轮”。

## 结论

- 静态阅读下，正文与代码口径一致、边界符合任务书六条裁决与主编约束；工程门未实跑，不能判“通过”，状态为“可预览、待调度方实跑”。

## 残余风险

- 所有 Python 改动未执行；`dashboard`/`attribution`/`catalog`/`report`/`longterm`/`governance` 的分母切换（v2 用 `eligible_users_strict`）与新增字段需实跑确认。
- `quarto render` 未跑：`@fig-b10-1` 空行修复与 `@tbl-b10-2` 表格前的空行、Mermaid 渲染、深浅 SVG 目检均未实机确认。
- 字数以 `scripts/count_cjk.py` 为准，当前为 `grep` 粗算，可能略超 8,300。
- L3 仅给四类工具类别与 NumPy 官方入口，未逐一点开验证链接；按任务书 §4.2 不点名厂商或商业产品，读者需按类别自行查官方文档。
- 合成夹具读数不是业务或因果结论；不进入案例圣经。

## 第 1 轮修改审查（2026-12-25，静态阅读；命令待调度方实跑）

| 审查项 | 修改内容 | 结论 |
|---|---|---|
| 报告字段一致性 | `report.py` 补 `prechecks`、`data_sources`、`caliber_versions_in_window`、`caliber_cross_version`、`caliber_note`；§7 正文按实际字段重写 | 通过（静态阅读） |
| 跨口径窗口对照 | `longterm.window_caliber_versions`；XP0001/XP0002 标 `not_comparable`；XP0005 可比且一致；XP0008 不一致 | 通过（静态阅读） |
| 治理长期行动项 | `governance.long_term_actions`、`registry[].long_term_action` | 通过（静态阅读） |
| L3 链接 | 第 1 轮曾补具体工具链接，第 2 轮按任务书 §4.2 改为类别入口 + NumPy 官方入口 | 已回改（见第 2 轮） |
| 分母变化副作用 | `dashboard` 只在 `status="ok"` 日检查 | 通过（静态阅读） |
| 拆解符号与算例 | §3 补 O/E 说明与乘法树算例 | 通过（静态阅读） |
| 五类原因统一 | §5/表/必做 3/自检参考思路统一为 5 类 | 通过（静态阅读） |

## 第 2 轮修改审查（2026-12-25，静态阅读；命令待调度方实跑）

| 审查项 | 修改内容 | 结论 |
|---|---|---|
| 渲染空行 | `@fig-b10-1` 前、“模块分工”前各补空行 | 通过（静态阅读） |
| v2 分母落地 | `data.denominator_field`/`row_denominator`；`dashboard`、`attribution`、`catalog.tree_check` 按版本取分母；测试断言 v2 日分母与率 | 通过（静态阅读；待实跑） |
| 治理键名 | 正文/表/README/REPORT 统一用 `conflicts`/`invalid_transitions`/`missing_reports`/`overdue_unarchived`/`quota_exceeded` | 通过（静态阅读） |
| 前置章号 | 章首第 11 行改为“基础册第 25/29 章”，与第 16 行一致 | 通过（静态阅读） |
| 术语表同步 | `GLOSSARY.md` 五类原因改为与正文一致分组 | 通过（静态阅读） |
| review record 结构 | 按 §2.10 补意图、改动、我跑了什么、我查了什么、发现、结论、残余风险 | 通过（静态阅读） |
| 纯 v2 窗口口径卡 | `report` 按 `window_versions` 选主指标卡版本，新增 `caliber_consistent`，仅一致时输出“一致” | 通过（静态阅读） |
| L3 边界 | 去掉具体工具点名，只给四类工具类别 + 主线工具 NumPy 官方文档；第 3 轮改为“只读类别地图、不查外部平台资料”，章节首时效与选做/挑战 3 同步 | 通过（静态阅读；NumPy 链接未逐一点开） |
| 全部 case 带字段 | `longterm` 提前返回分支补 `caliber_versions_in_window`；测试断言所有 case 均有该字段 | 通过（静态阅读） |
| 内部词清理 | `RUNS.md`/`REPORT.md`/`CHECKLIST.md` 改为“写作环境未实跑命令，请读者或调度方复跑后回填” | 通过（静态阅读） |
| 工程门 | pytest/ruff/format/compileall/quarto | 待调度方实跑 |
