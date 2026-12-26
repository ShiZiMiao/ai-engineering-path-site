# B15 AI 代码审查记录（review record）

> 测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是平台流程或招聘标准。
> 状态说明：本文件记录起草时的静态审查；“本次运行记录”小节留给读者或维护者在自己的环境复跑后填写。核对方法见 README 第 4 节与 `RUNS.md`：建 venv、装 `requirements.txt`，在 `code/shiguang/track-b/b15/` 跑 `launch_review.py` 五个子命令、缺陷夹具、`pytest`、`ruff`、`compileall`，把命令、结果、未验证项与日期写在本小节（可在自己的副本上填写，不要求修改本文件）。

## 意图

- 为方向 B 第 15 章（B15）《上线、复盘与作品集》提供一套可离线复跑的最小检查代码：上线清单、上线复盘、结论/证据链、作品集四入口与项目故事检查，以及 5 个练习 TODO。
- 守住边界：不重讲 B9–B14 已讲内容；不做真实发布、面试或招聘；不写就业承诺、薪资、公司面经；简历量化写法、STAR、常见追问留给下一章。

## 改动（审查范围）

- `book/track-b/15-launch-retro-portfolio.qmd`（正文 §1–§8 与章末块）
- `book/track-b/assets/images/b15/` 两对深浅 SVG
- `code/shiguang/track-b/b15/`：`launch_review.py`、`practice.py`、`fixtures/`、`tests/test_b15.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`、`.gitignore`

## 我跑了什么

- **未跑任何命令**：写作环境没有执行权限，`python launch_review.py ...`、`pytest`、`ruff`、`compileall`、`quarto render`、`count_cjk.py` 均未实际执行；`RUNS.md` 中相应行均标“未跑/未验证”。
- 仅做了只读的文本检查：核对夹具字段、前缀、`_notice`、脚本子命令与测试断言；字数以 `scripts/count_cjk.py` 复跑为准。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 数据与边界 | 静态 JSON 夹具、只读、无 `GEN_SEED`、无运行时随机；前缀 `LP`/`RT`/`CL`；作品集固定 `slot`；每个文件带 `_notice` | 通过（静态阅读；测试断言待实跑） |
| 判定规则 | `done` 需证据、`na` 需原因、`pending` 不算通过；行动项缺 owner/due/verification 或 `closed` 无验证失败；结论缺证据/字段/限定失败、`unverified` 缺说明失败并记 `skip`；作品集缺入口/路径/本地运行步骤/故事字段失败 | 通过（静态阅读） |
| 退出码 | `ok`→0；`ok_with_skip`/`skip`/`fail`→1；参数/输入/夹具错误→2（stderr `error:`，无 JSON） | 通过（静态阅读） |
| 相对路径 | `--fixture`/`--fixtures` 相对路径按调用者 cwd 解析 | 通过（静态阅读） |
| 只读与副本 | 测试只读夹具；副本测试写 `tmp_path`；`out/` 已忽略 | 通过（静态阅读） |
| 工程门 | pytest/ruff/format/compileall/quarto/count_cjk | 未跑（未验证） |

## 本次运行记录

- 读者/维护者按 README 第 3–4 节在自己的环境复跑后填写：命令、结果、未验证项与日期。起草阶段此处为空，不代表功能未完成；预期结果见 `RUNS.md`。

## 发现

- 起草阶段静态审查发现并已修：正文命令块缺建 venv/装依赖前置与退出码查看方法；正文称测试覆盖“副本先红后绿”但原测试只测缺陷副本；章首前置漏《数据管道与标注》；`check_checklist` 未读取契约类别且不查缺整类；正文未定义 claims 三值状态与 `partial` 计入 `passed`；`na` 记 `skip` 未写明；`summary` 输出字段漏 `stages`；`practice.py` TODO 的 skip 机制说明不清；PowerShell 复制副本与 `echo $LASTEXITCODE` 缺示例；§1 回链句过长；`cwd`/`slot`/`E5`/夹具首次无解释。以上已在本轮小修中修正，测试补 `test_summary_red_green_copy` 与 `test_checklist_unknown_and_missing_category`。

## 结论

- 本轮小修后，正文与代码口径一致、边界符合任务书与三条裁决；工程门仍需按 README 实跑核对，结果写入“本次运行记录”小节。

## 残余风险

- 本轮修改的 `launch_review.py`（读取契约类别、缺整类检查）与新增测试尚未实跑；需按 README 复跑 `checklist` 正常/缺陷夹具、`pytest`、`ruff`、`compileall` 确认。
- `quarto render` 未跑：`@fig-b15-*` / `@tbl-b15-*` 自动编号、Mermaid、深浅 SVG 目检均未实机确认。
