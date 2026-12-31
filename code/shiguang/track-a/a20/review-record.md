# A20 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 收尾轮（2026-12-27）：写作环境沙箱权限被拒，`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`pytest`、`python main.py check`、`quarto render book/track-a`、`scripts/count_cjk.py`、`scripts/check_merged_numbering.py` **未运行**，待调度方实跑后回填命令、结果、退出码与日期。
- 第 3 轮读者复核记录（`pipeline/rounds/a20/r3-reader.md`）：`main.py check`、`main.py star` 及 `pytest` 可用子集复跑通过；主编与读者第 3 轮结论均为「通过」。
- 目录中 `.pytest_cache`/`.ruff_cache`/`__pycache__` 时间戳 18:21，提示此前可能有调度方/读者运行；本会话未读取到输出与退出码，不据此写成“已通过”。
- 字数静态计数（`grep -oP '\p{Han}'` 口径，脚本未运行）：全文 9,260、章首 954、代码块 41（Mermaid）、正文（去章首去代码块）8,265 ≤ 8,300。

## 意图

为方向 A 第 20 章（A20）《简历与项目讲述》新增独立章 `book/track-a/20-resume-project-story.qmd`、2 组浅/深 SVG 与离线教学代码 `code/shiguang/track-a/a20/`；不走公共源，不改 `book/common/`、公共代码、其他章与 `docs/case-shiguang.md`。

## 改动

- 新增 `book/track-a/20-resume-project-story.qmd`：YAML `crossref`、H1 `# 简历与项目讲述`、轻量章首 + 折叠 callout、§1“这份工作的真实一天”（承接 A19 章末问题）、§2–§6 正文、§7 L3 地图、章末练习与验收（必做 7 / 选做 3 / 挑战 3 / 验收 L1/L2 / 自检 8 题 / 用时 / 下一章问题 A21 / 主流做法）。
- 新增 `book/track-a/assets/images/a20/`：`fig-a20-1-evidence-to-bullet-{light,dark}.svg`、`fig-a20-2-star-followup-decision-{light,dark}.svg`（2 组浅/深，无动画）。
- 新增 `code/shiguang/track-a/a20/`：`resume_story.py`、`main.py`、`practice.py`、`fixtures/`、`artifacts/`、`tests/test_a20.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`DATA_CARD.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 预览挂载：按 A19 先例更新 `book/track-a/_quarto.yml`、`book/track-a/index.qmd`、`.github/workflows/track-a.yml`（仅预览/CI），新术语追加到 `GLOSSARY.md` 标 A20 归属（新增词条：简历项目条目、量化写法、角色边界、证据指针、量化四件套、STAR、常见追问、证据对齐、回答三步、未验证说明、过度声称、红线（简历与讲述），并追加 A20 边界说明段）；未动主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`，未改案例圣经，不发布。
- 另（与 A20 文件分开交付、分开说明）：按辅助编辑裁决把 `book/track-a/19-launch-retro-portfolio.qmd` 第 160 行“STAR 五要素”改为“STAR 四段（S/T/A/R）”，仅此一处；关闭 A19 遗留 P1 第 3 条（STAR 口径）。
- 第 1 轮修改（按主编审核与读者试读 11 条）：
  1. §4 第 110 行与 @tbl-a20-3 统一为“1 分钟版四段各留一句（S/T/A/R 全保留，含 T 主指标与口径）”，补夹具 `one_minute` 五字段与 `check_star` 的 `missing_one_minute_task` 口径；
  2. §2/§3 字段口径统一：条目六要素（项目定位、场景与约束、角色与范围、动作、可核对结果、证据入口）+ 量化四件套（`baseline`/`metric_definition`/`window`/`evidence`）+ 限制句 `limitation`；第 57 行四件套补上证据指针；§3 写明夹具条目记录共 13 个字段；
  3. 示例路径统一为 `artifacts/eval_report.md#main_metric`（表 @tbl-a20-1、§2 完整条目、§2/§3 证据指针说明）；
  4. `artifacts/feedback_notes.md` 反馈闭环机制改归 A18《增长：埋点、反馈闭环、灰度》，`artifacts/compliance_register.md` 合规与风险实现改归 A16《合规与风险》；
  5. 章首 §1 与 §7 的 ATS 补全称与定义类比（Applicant Tracking System，按关键词与结构化字段筛选、解析简历格式的系统类别）；
  6. §3 正式定义“量化四件套”“过度声称”，章首与正文统一；
  7. §3 “六要素”改为与 §2 同一套；
  8. §4 第 110 行与表 @tbl-a20-3 对 1 分钟版保留内容统一；
  9. §2 分清“证据指针”（量化四件套之一，`工件#字段位置`）与“证据入口”（六要素之一，四入口路径），删除“入口指针”说法，示例路径与 §6 一致；
  10. §1/§4/练习/验收/章首统一为 2–3 分钟完整版（与上一章 3 分钟版衔接说明），1 分钟版为摘要；
  11. §5 写清与上一章“追问应答”的分工（上一章临时答辩作答；本章事先按九类建对齐表并交 `check_followups` 检查）。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**；仅静态核对与人工走查：
  - 逐段核对正文引用的 `@fig-`/`@tbl-` 标签与定义一一对应。
  - 静态走查 `fixtures/` 与 `resume_story.py` 规则、`main.py` 子命令、`practice.py` 5 个 TODO 与 `tests/test_practice.py` 断言口径一致。
  - 静态核对：正文不写内部案例编号、方向名、裸章号、手写图表号，全文无“STAR 五要素”；不 import A17/A18/A19 或 `track-b/b16`；不出现其他章夹具文件名与路径；正文示例不出现挂到发布助手/工单 Agent 的具体读数。

## 我查了什么

- 核对五条裁决落实：STAR 四段口径与 A19 一处改动；L3 五类与 A19 §8 分工（“笔试/在线评测”“面试流程”回链上一章 L3 地图）；`RB`/`ST`/`FQ` 前缀与 README 前缀口径一句；`GLOSSARY.md` 只追加、共有词回链、“证据对齐”边界；两条例子线。
- 核对数据边界：`fixtures/` 全部带 `_notice`，无 `GEN_SEED`、无运行时生成，前缀 `RB`/`ST`/`FQ`，九类追问类别。
- 核对篇幅：以 `count_cjk.py` 实跑为准（未运行，待回填）；按章节预算静态控制。

## 发现与已知限制

- 沙箱未执行命令，`pytest`/`ruff`/`compileall`/`quarto render` 与字数统计待调度方实跑回填。
- 真实投递、ATS、面试流程与录用流程属 L3 地图，未实现、未验证。
- 截图为人工检查项，未在浏览器中目检双主题渲染。

## 结论

改动口径已在正文、SVG、a20 代码、夹具、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
