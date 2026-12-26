# A3 运行记录

> 2026-12-24 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；Mock LLM + Mock Tools；无真实模型/API/网络）。所有场景为构造示例/测试夹具，不是 gold 数据集。

## 实跑结果（在 `code/shiguang/track-a/a03/`）

| 命令 | 结果 |
|---|---|
| `python main.py scenarios` | 退出码 0；列出 13 个构造场景（含 `loop_repeat`、`budget_tool_calls`、`escalate_approval/reject`、`shortcut_answer` 等） |
| `python main.py demo-loop` | 退出码 0；单步工具调用 `get_product` 成功，输出消息与 `tool_results` 清单；最终答 `SP004 高等数学教材：成色八成新，挂牌价 25元。` |
| `python main.py demo-retry` | 退出码 0；`retry_validation` 参数校验失败 → 错误回传 → 重试成功（`params` 中 `item_id` 由 123 校正） |
| `python main.py workflow` | 退出码 0；写工具 `escalate_human` 触发人工审批中断，生成 checkpoint；`workflow --scenario loop_repeat` 触发 `loop_detected` 降级；`--scenario budget_tool_calls` 触发 `budget_exceeded`；`escalate_reject` 首次中断 |
| `python main.py resume --thread-id t-escalate_approval --decision approve` | 退出码 0；恢复后 `approval_approved` → `tool_result` → `final_answer`（已记录转人工请求） |
| `python main.py trace --thread-id t-escalate_approval` | 输出审批/工具/最终答轨迹 |
| `python main.py eval` | 构造场景结果与轨迹对照；`budget_tool_calls` 轨迹匹配（degraded）、`escalate_approval/reject` 匹配、`shortcut_answer` 结果对轨迹错；分表不合成单一总分 |
| `python -m pytest -q` | 28 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 20 files already formatted / 退出码 0 |

修复记录：删除 `tests/test_a03.py` 未使用局部变量；`ruff --fix` 与 `format` 整理 import/格式；第 1 轮改稿后新增用例全部通过（25 → 28）。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/03-agent-tools.qmd`：终稿正文 **8273** 字（≤8300）；`preflight` 通过；`quarto render book/track-a` 通过（`_book/03-agent-tools.html` 生成）。
- 未验证：真实 LLM function calling/MCP/LangGraph 框架运行（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
- 本机只使用 Mock LLM/Mock Tools；结果不是真实模型能力读数。
