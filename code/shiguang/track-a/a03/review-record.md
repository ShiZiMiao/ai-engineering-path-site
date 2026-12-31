# A3 Review Record

> 状态：第 3 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿全部命令与 `quarto render book/track-a`（见 `RUNS.md`）。

## 意图

- 方向 A 第 3 章（A3）把 A1/A2 的“检索工具”升级为“模型自己选工具”的最小 Agent 闭环：
  function calling 循环、工具契约与读写分离、Pydantic v2 参数校验与 `loc/msg/type`
  错误回传、有限重试与降级、状态化工作流（State/节点/条件路由）、标准库 `sqlite3` 检查点
  与中断恢复、写工具审批、循环检测、执行预算、结果评测 vs 轨迹评测、多 Agent 概念地图。
- 三簇：C-A3-1 工具调用闭环与工具设计、C-A3-2 状态化工作流与执行控制、C-A3-3 Agent 评测。
- L1/L2 离线可复跑（Mock LLM/Mock Tools）；L3 只留接口草图与概念地图，不安装、不联网、
  不需要 key；多 Agent 只做概念地图与取舍表。

## 改动

- 新增 `book/track-a/03-agent-tools.qmd`（7 编号节 + 章末块）。
- 新增 `code/shiguang/track-a/a03/`：`config.py`、`schemas.py`、`trajectory.py`（`trace.py` 为短名导出入口）、`facts.py`、
  `mock_tools.py`、`mock_llm.py`、`retry.py`、`agent_loop.py`、`checkpoint.py`、
  `state_machine.py`、`fixtures.py`、`evaluator.py`、`main.py`、`config.json`、`tests/test_a03.py`、
  `README.md`、`DATA_CARD.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、
  `requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增 `book/track-a/assets/images/a03/`：`fig-a3-1-agent-tool-loop-{light,dark}.svg`、
  `fig-a3-2-stateful-workflow-{light,dark}.svg`；正文另含 Mermaid 图 `fig-a3-multiagent`。
- 未改主 `book/_quarto.yml`、`book/track-a/_quarto.yml`、`published.txt`，未改其他章。

## 我跑了什么

- 本轮修改阶段未执行命令（沙箱未授权命令执行）；上一轮（2026-12-24）调度方实跑记录见 `RUNS.md`（含 25 passed、ruff/format/compileall 与各命令）。本轮修改后的实跑与 render 待调度方回填 `RUNS.md`。
- 静态核对：章节结构、概念预算三簇、术语口径、数据只读复用、夹具口径、不出现 `WO` 编号、
  L1/L2 离线闭环与 L3 草图边界；本轮另核对输出结构（`tool_result`/`messages`/`tool_results`）、`resume` 已完成线程行为、场景计数 13、循环检测/预算与代码一致。

## 我查了什么

- 概念预算：3 簇（C-A3-1/2/3），§1 不计；术语首次给英文+定义+类比，区分第 49 章 RL 智能体/
  第 38 章模型检查点/第 60 章校验口径。
- 数据口径：只读 8 件商品、4 条规则、上一章知识库；不新增数据事实/ID/schema/seed/gold；
  `fixtures.py` 场景标“构造示例、测试夹具（Mock LLM，非真实模型输出）”；全章无 `WO` 编号。
- 代码口径：运行时标准库 + `pydantic==2.11.7`；检查点标准库 `sqlite3` + `.gitignore`；
  `escalate_human` 写工具必须审批、幂等；`search_kb` 只读上一章 `kb.jsonl`，读不到返回
  `kb_not_available`；`shortcut_answer` 构造场景演示“结果对轨迹错”。

## 发现

- 第 1 轮试读/审核指出并已修复：`demo-loop`/`demo-retry` 输出缺 `tool_result`、`messages`、`tool_results`、`transport_retry`；`workflow` 提示含 `approve|reject`；`resume` 对已 `done` 线程静默返回；§5 循环检测写了未实现的两种信号、`max_wall_ms` 未进 State；`RUNS.md`/`DATA_CARD.md`/`CHECKLIST.md`/`review-record.md` 场景数与实跑状态互相打架。
- 审核后小修已处理：正文 §2 终止原因表述、§6/README 的 `steps=4`、§5 预算阈值在 `config.json` 而 State 记已用量、§4 图注/SVG `<desc>` 按 `AgentState` 实际字段、§2 示例 `json.dumps(..., ensure_ascii=False)`、§3 三元组示例注明 `item_id="ABC"`、`main.py` 按 `feedback['code']` 打印前缀、README 两条拒绝分支线程名对应关系、`cmd_workflow` 打印 `degraded_reason=`、必做 6 区分循环/预算场景与审批分支、PII/CJK/MCP 名词白话解释。
- 待实跑确认：本轮修改后 `pytest` 计数与新增测试（`test_minimal_loop_report_includes_events_and_messages`、`test_minimal_loop_timeout_event_visible`、`test_scenarios_count`）、`demo-loop`/`demo-retry` 新输出、`workflow` 新提示、`resume` 非中断线程提示与 `last_approval`、`eval` 构造场景计数。
- 口径说明：`search_kb` 在上一章知识库文件不存在时返回结构化错误，正文与 README/DATA_CARD 已写明。

## 结论

- 第 1 轮修改完成；静态核对通过；本轮实跑与 render 待调度方回填后复核。

## 残余风险

- 待实跑：本轮修改后的 `demo-loop`/`demo-retry`/`workflow`/`resume`/`eval`/`trace`/`scenarios`、`pytest`、
  `ruff`、`format`、`compileall`、`quarto render book/track-a`、Mermaid/SVG 目检、字数复核。
- 未验证：macOS/Linux、远端 CI、干净环境重装依赖；L3 真实 function calling/MCP/LangGraph
  不安装、不运行，只概念地图与伪代码。
