# B16 AI 代码审查记录（review record）

> 测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是招聘标准、不是公司流程。
> 状态说明：本文件记录起草时的静态审查；“本次运行记录”小节留给读者或维护者在自己的环境复跑后填写。核对方法见 README 第 4 节与 `RUNS.md`：建 venv、装 `requirements.txt`，在 `code/shiguang/track-b/b16/` 跑 `resume_story.py` 四个子命令、缺陷夹具、`pytest`、`ruff`、`compileall`，把命令、结果、未验证项与日期写在本小节（可在自己的副本上填写，不要求修改本文件）。

## 意图

- 为方向 B 第 16 章（B16）《简历与项目讲述》提供一套可离线复跑的最小检查代码：简历项目条目与量化四件套、STAR 项目讲述、常见追问与证据对齐，以及 5 个练习 TODO。
- 守住边界：不重讲上一章《上线、复盘与作品集》的证据链、四入口、六段项目故事；不重讲 B11–B14 同层；不做真实投递、面试或招聘；不写就业承诺、薪资、公司面经、内推；本方向八股与业务场景留给下一章。

## 改动（审查范围）

- `book/track-b/16-resume-project-story.qmd`（正文 §1–§8 与章末块）
- `book/track-b/assets/images/b16/` 两对深浅 SVG
- `code/shiguang/track-b/b16/`：`resume_story.py`、`practice.py`、`fixtures/`、`tests/test_b16.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`、`.gitignore`

## 我跑了什么

- **未跑任何命令**：写作环境未执行 `python resume_story.py ...`、`pytest`、`ruff`、`compileall`、`quarto render`、`count_cjk.py`；`RUNS.md` 中相应行均标“待回填”。
- 仅做了只读的文本检查：核对夹具字段、前缀、`_notice`、脚本子命令与测试断言；字数以 `scripts/count_cjk.py` 复跑为准。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 数据与边界 | 静态 JSON 夹具、只读、无 `GEN_SEED`、无运行时随机；前缀 `RB`/`ST`/`QA`；独立项目示例；每个文件带 `_notice` | 通过（静态阅读；测试断言待实跑） |
| 裁决 1 | STAR 只查 S/T/A/R 四段与证据、角色、两版一致；夹具无 `learning` 字段；`star_gaps` 不查 L；正文 §4 一句点名 Learning，L2 验收有“不检查 Learning”的边界提及 | 通过（静态阅读） |
| 裁决 2 | 四件套必填；区间不设字段、不因缺区间判 `fail`；无假区间 | 通过（静态阅读） |
| 裁决 3 | ATS 风险与方法展开只在正文 §8 L3 地图与表格；章首、§1、L3 验收与章末边界句有“ATS 只作 L3 地图、未验证”的提及；风险限定为解析格式、关键词筛选、隐私与信息失真；代码不涉及 | 通过（静态阅读） |
| 裁决 4 | 夹具独立，不复用 B15；未改 `b15/`、B15 章节与 `docs/case-shiguang.md` | 通过（静态阅读） |
| 判定规则 | 条目缺四件套/字段 → `fail`，`unverified` 缺说明 → `fail`、有说明 → `skip`；STAR 缺段/证据/边界 → `fail`；追问类别未知、缺证据/限定/答案、`unverified` 缺说明 → `fail`；`summary` 汇总规则 | 通过（静态阅读） |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误→2（stderr `error:`，无 JSON） | 通过（静态阅读） |
| 相对路径 | `--fixture`/`--fixtures` 相对路径按调用者 cwd 解析 | 通过（静态阅读） |
| 工程门 | pytest/ruff/format/compileall/quarto/count_cjk | 未跑（未验证） |

## 本次运行记录

- 读者/维护者按 README 第 3–4 节在自己的环境复跑后填写：命令、结果、未验证项与日期。起草阶段此处为空，不代表功能未完成；预期结果见 `RUNS.md`。

## 发现

- 起草阶段静态检查已对齐：缺陷夹具 `RB9002` 证据定位为空、`role` 含角色夸大词、`status` 为 `unverified` 且缺说明；`ST9002` 的 `status` 为非法值 `done`；`QA9001` 类别不在九类且缺证据/限定。
- 测试 `test_bullets_missing_interval_not_fail` 显式验证“夹具无 interval 字段且全部 `verified` 时 `bullets` 为 `ok`”，防止缺区间被误判为 `fail`。
- 审核小修：`resume_story.py` 的必填字段、四件套、状态值、STAR 分段与追问类别均改为从 `contract.json` 读取（未写时回退默认值）；STAR 增加 `short_conclusion`/`long_conclusion` 两版结论文本一致性检查（`short_version_mismatch`）；追问夹具增加 `bullet_ref` 字段，便于 `align_followups` 与挑战 1 落地。

## 结论

- 正文与代码口径一致、边界符合任务书与四项裁决；工程门仍需按 README 实跑核对，结果写入“本次运行记录”小节。

## 残余风险

- `resume_story.py` 与测试尚未实跑；需按 README 复跑 `bullets`/`star`/`followups`/`summary` 正常与缺陷夹具、`pytest`、`ruff`、`compileall` 确认。
- `quarto render` 未跑：`@fig-b16-*` / `@tbl-b16-*` 自动编号、Mermaid、深浅 SVG 目检均未实机确认。
