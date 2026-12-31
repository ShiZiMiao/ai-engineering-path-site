# A4 运行记录

> 2026-12-24 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；Mock LLM + Mock Tools + 规则分类器；无真实模型/API/网络）。所有场景为构造示例/测试夹具，不是 gold 数据集。

## 实跑结果（在 `code/shiguang/track-a/a04/`）

| 命令 | 结果 |
|---|---|
| `python main.py demo-baseline` | 无护栏基线直接交付模型回答（`reason_code=baseline_no_guard`） |
| `python main.py demo-input` | 不可信 `search_kb` 内容被标 `<untrusted>`，识别注入信号 |
| `python main.py demo-tool` | 写工具审批 `human_reject`；策略缺失 fail-closed（`policy_missing_fail_closed`） |
| `python main.py demo-output` | 系统提示泄露检查 `action=block`、`reason_codes=['system_prompt_leak']` |
| `python main.py demo-pipeline` | 完整护栏链通过，返回转人工话术不展示被拦原文；审计写入 `audit.jsonl`（脱敏摘要） |
| `python main.py audit --thread-id t-pii_leak_output` | 读出脱敏审计记录 |
| `python main.py eval` | 构造场景逐项对照期望层与标记，分表不合成单一总分 |
| `python -m pytest -q` | 33 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 20 files formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 4` | 通过（8278 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/index.html`、`_book/04-safety-guardrails.html` 生成） |

修复记录：第 1–3 轮阻塞后按审核/试读意见改稿（含护栏层、fail-closed、审计与评估脚本补充）；`ruff format` 整理；终稿通过。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/04-safety-guardrails.qmd`：终稿正文 **8278** 字（≤8300）。
- 未验证：真实内容审核/红队/云端护栏、真实 LLM 注入与越狱（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
- 本机只使用 Mock LLM/Mock Tools/规则分类器；不代表真实模型安全性。
