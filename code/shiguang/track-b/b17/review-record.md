# B17 AI 代码审查记录（review record）

> 测试夹具/构造示例，不是数据集/不是题库/不是公司面经。示例参数，不是面试评分标准、不是招聘标准、不是公司流程。
> 状态说明：本文件记录起草时的静态审查；“本次运行记录”小节留给读者或维护者在自己的环境复跑后填写。核对方法见 README 第 4 节与 `RUNS.md`：建 venv、装 `requirements.txt`，在 `code/shiguang/track-b/b17/` 跑 `interview_prep.py` 四个子命令、缺陷夹具、`pytest`、`ruff`、`compileall`，把命令、结果、未验证项与日期写在本小节（可在自己的副本上填写，不要求修改本文件）。

## 意图

- 为方向 B 第 17 章（B17）《面试：本方向八股与业务场景》提供一套可离线复跑的最小检查代码：本方向核心概念追问、业务场景题、表达与模拟回答的结构检查，以及 5 个练习 TODO。
- 守住边界：不重讲前置各章原理与上一章《简历与项目讲述》的简历条目、量化写法、STAR 与追问证据对齐；不重讲 B11–B14 同层；不做真实面试、招聘或 ATS；不写就业承诺、薪资、公司面经、内推、押题；算法题、手撕与系统设计留给 E5。

## 改动（审查范围）

- `book/track-b/17-interview-b-track.qmd`（正文 §1–§8 与章末块）
- `book/track-b/assets/images/b17/` 两对深浅 SVG
- `code/shiguang/track-b/b17/`：`interview_prep.py`、`practice.py`、`fixtures/`、`tests/test_b17.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`、`.gitignore`

## 我跑了什么

- **未跑任何命令**：写作环境未执行 `python interview_prep.py ...`、`pytest`、`ruff`、`compileall`、`quarto render`、`count_cjk.py`（执行权限未允许运行脚本）；工程门由调度方实跑，`RUNS.md` 中相应行均标“待调度方实跑”。字数以 `grep` 统计复核：正文（去代码块、去章首）约 8,280 CJK。
- 仅做了只读的文本检查：核对夹具字段、前缀、`_notice`、脚本子命令与测试断言。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 数据与边界 | 静态 JSON 夹具、只读、无 `GEN_SEED`、无运行时随机；前缀 `IQ`/`BS`/`EX`；独立构造，不复用 B16 的 `RB`/`ST`/`QA`；每个文件带 `_notice` | 通过（静态阅读；测试断言待实跑） |
| 裁决 1 | B 册收束放在章末块收束段（2–3 句），无新 H2/H3；不另立册末页；含四条就业验收与能投/不能投/还差什么；不写就业承诺 | 通过（静态阅读） |
| 裁决 2 | ATS 只在 `@tbl-b17-6-l3-map` 保留 1 行回链（类别名 + 见上一章 L3 地图），正文无 ATS 说明段，不重复前提/风险/验证点；全表标“未验证” | 通过（静态阅读） |
| 裁决 3 | 问题域 7 类、场景类型 6 类不增不减不改名；不按公司/岗位，不写“大厂必考”“某公司高频” | 通过（静态阅读） |
| 裁决 4 | `contract.json` 写全 7/6/5/3/4 并标“示例参数，不是面试评分标准”；`required_steps` ⊂ `allowed_steps`；检查只做结构/字段/枚举/步骤/检查词，不评主观质量；`ref` 存在性留 `align_answers` 与挑战 1 | 通过（静态阅读） |
| 裁决 5 | 全文（§1、夹具、练习、自检、README、RUNS、CHECKLIST）不出现“拾光集市”、平台/公司名、面经原文、薪资、内推、真实或构造读数；所有示例标“构造示例”；未改 `docs/case-shiguang.md`、未新增 `§6.x`、未改 B1–B16 | 通过（静态阅读 + grep） |
| 判定规则 | 概念缺字段/topic 未知/过度声称/未验证缺说明 → `fail`；场景同理；表达缺字段/steps 规则/红线词/未验证缺说明 → `fail`；`ref_not_found` 不默认判 `fail`；`summary` 汇总规则 | 静态阅读核对，待实跑 |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误→2（stderr `error:`，无 JSON） | 静态阅读核对，待实跑 |
| 相对路径 | `--fixture`/`--fixtures` 相对路径按调用者 cwd 解析 | 静态阅读核对，待实跑 |
| 工程门 | pytest/ruff/format/compileall/quarto/count_cjk | 待调度方实跑 |

## 本次运行记录

- 读者/维护者按 README 第 3–4 节在自己的环境复跑后填写：命令、结果、未验证项与日期。起草阶段此处为空，不代表功能未完成；预期结果见 `RUNS.md`。

## 发现

- 起草阶段静态检查已对齐：缺陷夹具 `IQ9001` topic 未知且缺多个必填字段；`IQ9002` 含过度声称词；`IQ9003` `unverified` 缺说明；`BS9001` 缺字段且 `scenario_type` 未知；`BS9002` 含过度声称词；`BS9003` `unverified` 缺说明；`EX9001` 缺 `ref`/字段且 `steps` 不足；`EX9002` 含红线词与未知步骤；`EX9003` 的 `ref` 不在概念/场景 id 中（默认单阶段不判 `fail`，供 `align_answers` 与挑战 1）；`EX9004` `status` 非法。
- 测试 `test_expression_ref_not_found_not_fail_by_default` 显式验证 `EX9003` 不进入 `failed`、以 `unverified` 进入 `skipped`，防止默认校验误判 `ref_not_found`。

## 结论

- 正文、夹具与代码口径一致，边界符合任务书与五项裁决；工程门与运行脚本仍需按 README 实跑核对，结果写入“本次运行记录”小节。

## 残余风险

- `interview_prep.py` 与测试由调度方实跑；需按 README 复跑 `concepts`/`scenarios`/`expression`/`summary` 正常与缺陷夹具、`pytest`、`ruff`、`compileall` 确认。
- `quarto render` 待调度方实跑：`@fig-b17-*` / `@tbl-b17-*` 自动编号、Mermaid、深浅 SVG 目检均未实机确认；`book/track-b/_quarto.yml` 与 `book/track-b/index.qmd` 已加入本章条目。
- 真实面试、在线评测与 ATS（L3 地图）未验证。
