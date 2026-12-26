# 第 62 章运行记录

| 日期 | 命令 | 端点/模型 | 读数/结果 | 状态 |
|---|---|---|---|---|
| 2026-12-17 | 正文 CJK 统计（改动前） | — | 正文（§1–§8 + 章末块）8,232（其中 §1–§8 7,331、章末块 901；均不含章首/代码块）；章首 502；全文（不含代码块）8,734；含代码 9,027；代码块内 CJK 293 | 已统计（grep 口径） |
| 2026-12-22 | 正文 CJK 统计（本轮新增重新生成/导出后） | — | 全文 CJK 8,836；去掉代码块 8,753；章首 540；正文 8,213（`scripts/count_cjk.py` 口径） | 已统计（调度方实跑） |
| 2026-12-22 | `python -m pytest -q` | 离线 | 65 passed in 15.73s（含新增 state 测试） | 通过（调度方实跑） |
| 2026-12-22 | `ruff check .` / `ruff format --check .` / `python -m compileall -q .` | 离线 | All checks passed / 17 files already formatted / compile ok | 通过（调度方实跑） |
| 2026-12-23 | Windows 11 无头 Chrome + Streamlit 实测（`demo_server.py --delay 0.01` + `streamlit run app.py --server.address 127.0.0.1`） | 教学回放 8768 → 8502 | 发“SP001 还在吗？”→ 完整回复（日志 `chat.request`/`chat.response` 200、`stream_completed: true`）；点“重新生成上一条”→ 再发一次请求（第二条 `chat.request`/`chat.response` 200），历史仍 2 条消息、user 仍 1 条；点“导出对话（Markdown）”→ 下载 `chat.md`（标题/用户/助手齐全、无 system）；点“清空对话”→ 导出与重新生成按钮禁用 | 通过（调度方实跑） |
| 2026-12-23 | 失败注入浏览器实测（`cut` / `401` / `429 --fail-times 2` / `not_sse --fail-times 1` / `500 --fail-times 0`） | 教学回放 8768 → 8502 | 见下方“失败注入实测记录”：`cut` 保留半句+warning+重试可用；`401` 1 次请求不重试；`429` 第 3 次成功且出现第 1 次失败提示；`not_sse` 自动降级整段返回；`500` 3 次请求后报服务端错误 | 通过（调度方实跑） |
| 2026-12-22 | `quarto render`（book） | 全书 | ch26 页面/Mermaid/双主题 | 通过（调度方本地） |
| 2026-12-23 | Ollama 真机（Linux + H20-3e，仅 GPU0；Ollama 0.40.25，`qwen2.5:0.5b` Q4_K_M） | 第 51 章模型 | 流式 + 非流式（`chat_client` → `/v1/chat/completions`） | 通过：均返回“1+1等于2。”；流式原先中文乱码，已修复 `chat_client.py` 强制 UTF-8 并新增回归测试 |
| 2026-12-23 | Linux 浏览器 UI（远端 Linux + SSH 隧道 → Windows 无头 Chrome CDP） | Linux 8505 经 18505 转发 | 标题/侧栏/3 轮/Markdown（6 strong、9 li、3 pre）/清空/重新生成与导出按钮可用/F5 丢历史 全部通过 | 通过（调度方实跑） |
| — | macOS 完整浏览器 UI | — | — | macOS 代码门由 `macos-latest` CI 通过（2026-12-23）；macOS 浏览器 UI 未验证（无 macOS 环境） |
| 2026-12-22 | CI `ch62.yml` | GitHub Actions | — | 通过（push 7d622fb） |

## 侧栏功能实测记录（2026-12-23，Windows 11 无头 Chrome CDP）

通用清单补测（`scripts/ui_checklist_e2e.py`）：3 轮对话（SP001/议价/成色）、Markdown 渲染（2 strong/1 ul/3 li/1 pre）、敏感问题转人工、清空回到空状态、F5 后历史丢失、双标签页 SP001/SP002 互不相通、标题与侧栏不显示 key —— 全部通过；`pip show streamlit` = 1.68.0；`.env.example` 只含占位且 `.env` 未入库。

1. 启动：`python demo_server.py --port 8768 --delay 0.01`；`streamlit run app.py --server.address 127.0.0.1 --server.port 8505`。
2. 发送“SP001 还在吗？”→ 出现完整 assistant 回复（成色：九成新 / 挂牌价：300 元）；服务端日志一条 `chat.request` + `chat.response`（200、`stream_completed: true`）。
3. 点“重新生成上一条”→ 服务端日志出现第二条 `chat.request` + `chat.response`；页面仍是 1 条 user、1 条 assistant，user 没有重复。
4. 点“导出对话（Markdown）”→ 浏览器下载 `chat.md`；内容以 `# 拾光集市客服对话` 开头，含 `## 用户`、`## 助手`，不含 `system`。
5. 点“清空对话”→ 消息清空，“导出对话（Markdown）”与“重新生成上一条”均为禁用。
6. 边界：界面没有“停止生成”按钮（按设计不支持中途停止）；刷新/新标签页会丢失当前会话历史。

## 失败注入实测记录（2026-12-23，无头 Chrome CDP）

同一套启动方式，每次换 `demo_server.py --fail-mode <模式> --fail-times <N>` 与全新浏览器会话：

| 场景 | 命令/模式 | 页面表现 | 日志事件 |
|---|---|---|---|
| 断流 | `cut --fail-times 0` | 保留已到半句 + warning“回复不完整…已收到内容只留在页面，不写入历史”；历史不追加半句；输入框禁用、`重试上一条` 可用、`重新生成上一条` 禁用 | `chat.request` 1、`stream_incomplete` 1 |
| 鉴权失败 | `401 --fail-times 0` | `调用失败：鉴权失败（401）…` + “失败不会追加假 assistant”；输入框禁用、`重试上一条` 可用 | `chat.request` 1、`chat.error` 1（无 `chat.retry`） |
| 限流后恢复 | `429 --fail-times 2` | 运行中捕获到“第 1 次尝试失败…”重试提示；最终得到完整回复并恢复输入框 | `chat.request` 3、`chat.error` 2、`chat.retry` 2、`chat.response` 1 |
| 非流式降级 | `not_sse --fail-times 1` | 流式失败后自动整段返回，页面出现“当前端点流式不可用，已改用整段返回。 usage（教学估算）：prompt=106 completion=61” | `chat.request` 2、`chat.error` 1、`ui.fallback` 1、`chat.response` 1 |
| 服务端持续失败 | `500 --fail-times 0` | `调用失败：服务端错误（5xx）…` + “失败不会追加假 assistant”；输入框禁用、`重试上一条` 可用 | `chat.request` 3、`chat.error` 3、`chat.retry` 2 |

补充：`cut` 的 warning 与 `401`/`500` 的错误文案与 `errors.py` 的 `user_hint()` 一致；`429` 的第 1 次失败提示为运行中短暂出现（`retry_slot`），结束后被成功回复替换。<br>实测脚本：`scripts/ch62_failmodes_e2e.py`。

## Ollama 真机实测记录（2026-12-23，Linux + H20-3e 仅 GPU0）

`SHIGUANG_CHAT_BASE=http://127.0.0.1:11435`、`SHIGUANG_CHAT_MODEL=qwen2.5:0.5b`（Ollama 0.40.25、Q4_K_M），用 `chat_client.chat_stream` 与 `chat_client.chat` 直接请求 `/v1/chat/completions`，提问“用一句话回答：1+1等于几？”：

1. 首次流式：返回 13 个字符的乱码（`1+1ç­äº2ã`）——根因是 Ollama 的 SSE 响应不带 charset，`requests.iter_lines(decode_unicode=True)` 按 ISO-8859-1 解码；修复为在解析 SSE 前显式设置 `resp.encoding = "utf-8"`。
2. 复测流式：0.05 s，7 个字符 `1+1等于2。`；非流式：0.05 s，`prompt_tokens=39`、`completion_tokens=7`，文本 `1+1等于2。`。
3. 回归测试：`tests/test_client.py::test_stream_uses_utf8_when_server_omits_charset`；`pytest` 66 passed、`ruff check` 与 `ruff format --check` 通过。

## 字数与节长

- 当前正文 8,213（`scripts/count_cjk.py` 口径），在 8,000–8,300 内。
- 章首 540；全文（不含代码块）8,753，含代码 8,836。
- 口径：`scripts/count_cjk.py`（去代码块、去章首）；节长为估算，不作验收线。

## 说明

- 本表只记录实际跑过的命令与结果；未跑项保留“待浏览器实跑/未实跑/未验证”。
- 写作会话尝试运行 `ruff check`、`python -m compileall`、`pytest`、`quarto render` 时被权限层拒绝；调度方已于 2026-12-22 复跑 `pytest`（65 passed）、`ruff check`、`ruff format --check`、`compileall` 并记入上表；2026-12-23 用无头 Chrome 实测了正常流式、重新生成、导出、清空，以及 `cut`/`401`/`429`/`not_sse`/`500` 失败注入界面。
- `demo_server.py` 的回复是构造示例，不是模型输出；流式不返回 `usage`；
  非流式 `usage` 是教学估算，不是账单。
- 失败注入只用于教学：`--fail-times` 默认 1（第一次失败、之后恢复），0 表示持续失败；
  真实 401 不会自愈。
- 手动 UI 清单见 `CHECKLIST.md`。
- 依赖锁定 `streamlit==1.68.0`（requirements 与 pyproject 一致）；`pytest` 与浏览器实测（正常流式/重新生成/导出/清空 + 失败注入 5 场景）均已通过。
