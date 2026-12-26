# A3 完成自检清单

> 第 1 轮修改后：本轮照主编小修意见同步了正文与代码——`main.py` 的 `_print_loop` 按 `feedback['code']` 打印前缀（`validation_error:`/`bad_json:`/`unknown_tool:`），`cmd_workflow` 增加 `degraded_reason=` 行；正文 §2/§3/§4/§5/§6/章末与 README、SVG `<desc>` 按 `AgentState` 实际字段、`steps=4`、`json.dumps(..., ensure_ascii=False)`、`demo-retry` 示例、PII/CJK/MCP 白话解释同步；本轮改动前的第 1 轮修改与实跑状态见 `RUNS.md`。**本轮修改后的工程门与实跑读数待调度方回填**；未验证项如实保留。

| 门 | 检查 | 状态 |
|---|---|---|
| G1 结构 | H1 `# Agent 与工具调用`（不写章号）；7 编号节 + 1 unnumbered 章末块；前置 A1/A2 + 基础册第 60/61/62 章；跨章引用无悬空 | 通过（静态核对）；未改 `book/_quarto.yml` 与 `published.txt` |
| G2 代码 | `demo-loop` / `demo-retry` / `workflow` / `resume` / `eval` / `trace` / `scenarios`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` | **待调度方实跑**（上一轮修改前实跑：25 passed；本轮新增测试与输出改动后待重跑） |
| G3 事实 | 只读复用 8 件商品、4 条规则、上一章知识库；不新增数据事实/ID/schema/seed/gold；场景夹具标“构造示例、测试夹具（Mock LLM，非真实模型输出）”；不出现 `WO` 编号 | 通过（静态核对）；场景数统一为 13 |
| G4 教学 | 3 个概念簇 C-A3-1/2/3；“真实一天”§1 不计簇；L1→L2→L3；无“显然/易得/众所周知”；练习分必做/选做/挑战 | 通过（静态核对）；§5 循环检测/预算已与代码一致 |
| G5 一致 | 术语首次给英文+定义+类比（Agent、function calling、MCP、Checkpoint、HITL、Loop Detection、Execution Budget、Outcome/Trajectory Evaluation、Mock LLM/Mock Tool 等），与第 49 章 RL 智能体/第 38 章模型检查点/第 60 章校验口径区分；案例字段/代码风格与 A1/A2 一致 | 通过（静态核对）；`GLOSSARY.md` 已补 A3 术语 |
| G6 工程 | 类型注解、logging、config、pytest、README/DATA_CARD/RUNS/CHECKLIST/review-record；`.gitignore` 覆盖检查点 sqlite3 | 通过（静态核对）；CI `track-a.yml` 未改（按任务书不改发布与配置） |
| G7 时效/算力 | 工具层给官方入口并标“写作时主流做法”；CPU-only；安装依赖需联网一次、装好后运行时离线无 API key；L3 只留草图/地图并标未验证 | 通过（静态核对） |
| G8 AI 审查 | review-record 已按固定字段写；未实跑项如实标“待调度方实跑/未验证” | 通过（静态核对） |

## 字数

- `scripts/count_cjk.py book/track-a/03-agent-tools.qmd`：待调度方实跑复核（目标 8,000、硬上限 8,300；上一轮初稿 7,976，本轮有增删）。

## 已知未验证 / 待回填

- 本轮修改后的 `demo-loop` / `demo-retry` / `workflow` / `resume` / `eval` / `trace` / `scenarios`、`pytest`、`ruff`、`format`、`compileall`：**待调度方实跑**。
- `quarto render book/track-a`、Mermaid 渲染、浅/深色 SVG 目检：待调度方实跑。
- 字数复核：待调度方实跑。
- macOS/Linux、远端 CI、干净环境重装依赖：未验证。
- L3：真实 function calling、MCP、LangGraph：不安装、不运行（只概念地图与伪代码，未验证）。
