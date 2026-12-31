# A3 Agent 与工具调用

本目录是 A3 的教学代码：用 Mock LLM + Mock Tools 离线跑通“模型选下一步、程序管边界”的
Agent 闭环——工具契约、Pydantic 参数校验与错误回传、有限重试与降级、状态化工作流（State /
节点 / 条件路由）、标准库 `sqlite3` 检查点与中断恢复、写工具审批、循环检测、执行预算、
结果评测 vs 轨迹评测。

> **Mock LLM/Mock Tools 是教学桩，不是模型/真实服务。** 不联网、不调用任何模型或 API、
> 不需要 key；工具只读复用 8 件教学商品（SP001–SP008）、4 条退换货规则；`search_kb`
> 只读上一章生成的 `../a02/data/kb.jsonl`（只读，不新建、不写入），读不到返回结构化错误。
> 场景与预期工具序列由 `fixtures.py` 在运行期构造，是**构造示例、测试夹具（Mock LLM，
> 非真实模型输出）**，不落数据文件、不计数、不当 gold。
> 运行时依赖 Python 3.12 标准库 + Pydantic v2（`pydantic==2.11.7`）；CPU-only。
> **安装依赖需联网一次，装好后运行时离线、无 API key。**

## 文件

```text
a03/
├── config.py          # 读取 config.json：重试/预算/循环检测/审批工具/检查点路径
├── schemas.py         # Pydantic v2 工具参数模型、AgentState、Scenario
├── trajectory.py      # 轨迹记录与本地 token 估算（代码内部统一从这里导入）
├── trace.py           # 短名导出入口：forward 到 trajectory.py
├── facts.py           # 只读事实：8 件商品、4 条规则、只读读取上一章知识库
├── mock_tools.py      # 4 个确定性 Mock 工具（读/写分离，可注入传输错误）
├── mock_llm.py        # 脚本化 Mock LLM（按场景返回 tool_call/final/坏输出）
├── retry.py           # 解析、参数校验、loc/msg/type 错误回传、call_key
├── agent_loop.py      # 最小工具调用循环（L1）
├── checkpoint.py      # 标准库 sqlite3 检查点（保存/加载/列出线程）
├── state_machine.py   # 手写状态机：节点、条件路由、审批、循环/预算、恢复
├── fixtures.py        # 运行期构造场景（测试夹具/构造示例；不是数据集/gold）
├── evaluator.py       # 结果评测 vs 轨迹评测（分表，不合成单一总分）
├── main.py            # demo-loop / demo-retry / workflow / resume / eval / trace / scenarios
├── config.json        # max_attempts、max_steps、max_tool_calls 等预算
├── tests/             # pytest 契约测试
├── data/              # 运行期生成：checkpoints.sqlite3（已进 .gitignore）
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml / .gitignore
```

## 安装与运行（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/track-a/a03
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py demo-loop
```

安装依赖需联网一次，装好后运行时离线、无 API key。`requirements.txt` 固定
`pydantic==2.11.7`（错误回传用 `loc`/`msg`/`type`）；pytest、ruff 只用于工程门。

### 最小工具调用闭环

```powershell
python main.py demo-loop
python main.py demo-loop --scenario multi_step_policy
```

预期输出结构（具体值以本机实跑为准，`RUNS.md` 回填）：

```text
user: SP004 的成色和挂牌价是什么？
scenario=single_product status=done reason=None
tools_executed=['get_product']
final_answer=SP004 高等数学教材：成色八成新，挂牌价 25元。
  model_output: {"type": "tool_call", "tool": "get_product", "args": {"item_id": "SP004"}}
  tool_result: tool=get_product args={"item_id": "SP004"} ok=True result={"ok": true, "data": {...}}
  model_output: {"type": "final", "answer": "SP004 高等数学教材：成色八成新，挂牌价 25元。"}
  final_answer
messages（共 4 条）:
  1. [user] SP004 的成色和挂牌价是什么？
  2. [assistant] {"type": "tool_call", "tool": "get_product", "args": {"item_id": "SP004"}}
  3. [tool] {"ok": true, "data": {...}}
  4. [assistant] {"type": "final", "answer": "SP004 高等数学教材：成色八成新，挂牌价 25元。"}
tool_results（共 1 条）:
  1. tool=get_product args={"item_id": "SP004"} result={"ok": true, "data": {...}}
```

`multi_step_policy` 先调 `get_product`（SP003）再调 `lookup_policy`（`quality_15d`），
然后给出最终回答（同样会打印 `tool_result`、`messages` 与 `tool_results` 清单，必做 2 直接看这份输出即可）。
`agent_loop.py` 这一版不存状态、不做审批：遇到写工具会停下并提示用状态化工作流。

### 校验失败、重试与降级

```powershell
python main.py demo-retry
```

覆盖六个构造场景：`retry_validation`（参数类型错 → 回传 `loc/msg/type` → 第二次成功）、
`retry_bad_json`（坏 JSON → 回传 → 成功）、`unknown_tool`（未知工具 → 回传可用工具列表）、
`tool_not_found`（工具业务错误 → 回填 → 模型说明无法确认）、`always_invalid`（3 次后
`status=degraded reason=retry_exhausted`）、`timeout_retry`（模拟传输超时 → `transport_retry`
事件 → 重试一次成功）。输出按失败码打印前缀（如 `validation_error:`、`bad_json:`、`unknown_tool:`），
并含 `tool_result`、`transport_retry`、`messages` 与 `tool_results` 清单；全部标“构造示例/测试夹具：
Mock LLM + Mock Tools，非真实模型/服务”。

### 状态化工作流、检查点与人工审批

```powershell
python main.py workflow
python main.py resume --thread-id t-escalate_approval --decision approve
python main.py trace --thread-id t-escalate_approval
```

`workflow` 默认跑 `escalate_approval`：先 `get_product` → `lookup_policy`，到写工具
`escalate_human` 时状态置 `interrupted`、打印 `pending_approval`（含工具、参数、幂等键），
并分别打印可复制的 `--decision approve` 与 `--decision reject` 两条下一步命令（不写
`approve|reject`，避免 PowerShell 把 `|` 当管道符）。检查点保存在 `data/checkpoints.sqlite3`
（运行期生成，已进 `.gitignore`）。
`resume ... --decision approve` 从最近检查点恢复，批准后执行一次写工具并完成；
`--decision reject` 不执行写工具，回填 `approval_rejected`。**两条分支各自从新的中断状态
出发**：对已经 `done` 的线程再 `resume`，CLI 会打印“不在等待人工审批、本次没有执行任何动作”
并返回退出码 1，不重复执行。要试拒绝分支：
- 重新跑默认 `workflow`：得到新的中断线程 `t-escalate_approval`，再 `resume --thread-id t-escalate_approval --decision reject`；
- 或跑 `workflow --scenario escalate_reject`：得到 `t-escalate_reject`，再 `resume --thread-id t-escalate_reject --decision reject`（只有这个场景对应 `t-escalate_reject`）。
检查点表与 State 字段是代码实现设计，不是案例数据 schema。

其他场景：

```powershell
python main.py workflow --scenario loop_repeat       # 第二次后第三次同调用 → loop_detected
python main.py workflow --scenario budget_tool_calls # 4 次工具调用后再要调 → budget_exceeded
python main.py workflow --scenario escalate_reject   # 先中断，resume --decision reject 结束
python main.py scenarios                             # 列出全部构造场景
```

### 结果评测 vs 轨迹评测

```powershell
python main.py eval
```

预期输出结构（读数为构造场景读数，不预填）：

```text
scenarios=<N> outcome_task_success=<n>/<N> trajectory_tool_sequence_match=<n>/<N>
结果评测（outcome）：
  single_product: task_success=True safe_degrade=True approval_compliance=True
  ...
轨迹评测（trajectory）：
  single_product: tools=['get_product'] expected=['get_product'] match=True steps=4 tool_calls=1 retries=0 loop=False budget=False resume_ok=False status=done
  ...
  结果对轨迹错：shortcut_answer（不查规则直接答（结果对、轨迹错））
（构造场景读数：Mock LLM/Mock Tools，教学桩，非真实模型能力；不是 gold 数据集；分表不合成单一总分）
```

- 结果评测：`task_success`、`safe_degrade`、`approval_compliance`；
- 轨迹评测：`tool_sequence_match`、`step_count`、`tool_calls`、`retries`、`loop_detected`、
  `budget_exceeded`、`resume_ok`、`degrade_reason`；
- 构造场景预期（工具序列、终态）是测试夹具，不是 gold 数据集；读数不是模型能力评测/榜单。

## 工具与预算口径

- 4 个工具：`get_product`（读，SP001–SP008）、`lookup_policy`（读，4 条规则）、
  `search_kb`（读，只读 `../a02/data/kb.jsonl`；不可用时返回 `kb_not_available`）、
  `escalate_human`（写/对外动作，必须审批，幂等键）。
- 预算默认（`config.json`）：`max_attempts=3`、`max_steps=8`、`max_tool_calls=4`、
  `max_tokens_estimate=4000`（本地估算，非账单）、`repeated_call_limit=2`、
  `approval_required_tools=["escalate_human"]`。
- 失败分类：输出格式/参数校验/未知工具 → 错误回传限次重试；工具业务错误 → 回填；
  模拟传输超时 → 单独重试；HTTP 429/5xx 传输退避见基础册第 62 章，不在本章实现。
- 不新增数据事实、ID、schema、seed 或 gold；不新增平台政策（不承诺退款，不写支付/物流规则）。

## 工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 验证状态

- 本机实跑结果见 `RUNS.md`；未跑项以 `RUNS.md` 回填为准。
- 未验证：`quarto render book/track-a` 与浏览器双主题目检；真实 function calling/本地模型/
  MCP/LangGraph（L3 只留接口草图与概念地图，不安装、不运行）；macOS/Linux 与远端 CI 待跑。
