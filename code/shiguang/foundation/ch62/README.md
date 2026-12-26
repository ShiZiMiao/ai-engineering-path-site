# 第 62 章 流式输出、错误处理与工程打磨

本章在第 61 章的非流式聊天页面上加四件事：流式增量、错误分类与重试、配置启动校验、
结构化日志与失败路径测试。L1/L2 的默认路径完全离线：`demo_server.py` 是**教学回放服务**，
按 OpenAI 兼容形状返回预置中文回复；它不是模型、不联网、不需要 API key。真实对话可以接
第 51 章的 Ollama（L2 配置路径；已装者跑通一轮，未装者标“未实跑”）。

> 页面是单用户、本地教学应用：历史只存在 `st.session_state` 里，F5/新标签页会开新会话并
> 丢失历史。本章不做持久化、鉴权、部署、服务端限流、RAG/Agent；这些在方向 A。
> 流式 chunk 的首/末形状与 `Connection: close` 是教学简化，不是 OpenAI 协议要求。

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch62
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

不是 3.12 时用 `py -3.12 -m venv .venv`；激活失败时，把下面命令里的 `python`
换成 `.venv\Scripts\python.exe`。macOS/Linux 用 `python3.12 -m venv .venv` 与
`source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

依赖锁定候选版本 Streamlit `1.68.0`（`requirements.txt` 与 `pyproject.toml` 一致）；
调度方安装后先跑 app 冒烟与 `pytest`，升级前同样，不要只改一处版本。

## 离线跑通（两个终端）

终端 A：

```powershell
python demo_server.py --port 8768 --delay 0.03
```

`--delay 0.03` 让每个 SSE 块之间停 30ms，肉眼能看见逐字出现；不写就是 0。

预期输出：

```text
教学回放服务已启动：http://127.0.0.1:8768
它返回预置回复，不是模型；失败模式=none；每块延迟 0.03s。
另开终端运行 streamlit run app.py --server.address 127.0.0.1。Ctrl+C 停止。
```

终端 B（保持 venv 激活）：

```powershell
streamlit run app.py --server.address 127.0.0.1
```

浏览器打开 `http://127.0.0.1:8501`。先发：

```text
SP001 还在吗？
```

预期：assistant 气泡逐字出现，最后显示 SP001 的成色与挂牌价（Markdown 列表），
侧栏显示后端、模型、流式开关状态与“流式不返回用量”。

**端口**：教学服务 8768，Streamlit 8501，Ollama 11434。第 61 章 README 的 8767
备用端口也是 8768，两章不同时开服务；8768 被占用时用 `--port 8769`，同步改 `.env`。

## 页面里要验证什么

- 流式：提交后先出现第一段，再逐字补齐；首字时间明显早于整段完成时间。
- 完整才入历史：正常结束后页面自动重跑，历史里是完整的 assistant，`st.session_state.messages` 最后一条是 assistant；F5/新标签页仍会丢历史。
- 断流：`--fail-mode cut --fail-times 0` 时页面保留已到文本并显示 `st.warning`，
  历史里**没有**半句 assistant；侧栏“重试上一条”可用，输入框被禁用。
- 重试：`--fail-mode 429 --fail-times 2` 时页面会显示“第 1 次尝试失败…”，
  第 2 次仍失败，第 3 次成功；日志里有 `chat.retry` 与总等待。
- 限流/密钥/5xx：`--fail-mode 401|429|500 --fail-times 0` 分别看到鉴权、限流、
  服务端错误提示；401 不重试，429/5xx 在重试次数内重试。
- 非流式降级：`--fail-mode not_sse --fail-times 1` 时第一次流式请求失败，
  页面自动改用整段返回，并显示“已改用整段返回”。
- 配置校验：把 `.env` 的 base 改成 `http://127.0.0.1:8768/v1`、timeout 改 0、
  model 留空，页面启动即列出问题并停止；不会等第一次对话才报错。
- 日志：终端 B 每行一个 JSON；含 `event/status/code/attempt/latency_ms/ttft_ms/
  chars_received/stream_completed`，不含用户原文与 key。
- F5/新标签页：历史丢失；这是 `session_state` 的内存边界。
- 两个浏览器标签页的历史互不相通。
- 重新生成上一条：最后一轮已完成（最后一条是 assistant、前一条是 user）时按钮可用；点击后去掉最后一条 assistant，用同一条 user 重新请求，历史里不会多出第二条 user。
- 导出对话（Markdown）：有 user/assistant 历史时可用；下载 `chat.md`，含 `# 拾光集市客服对话` 标题与 `## 用户` / `## 助手` 分节，不含 system。

## 侧栏：重新生成与导出

- **重新生成上一条**：`state.can_regenerate(messages)` 只对“最后一条是 assistant 且前一条是 user”的已完成轮次返回可用；点击后 `state.drop_last_assistant(messages)` 去掉最后一条 assistant，再用同一条 user 重新请求。演示：发“SP001 还在吗？”并等回复完整结束，点“重新生成上一条”，应看到最后一条 assistant 消失、同一条 user 保留，随后新回复逐字出现并写入历史，user 没有重复。
- **导出对话（Markdown）**：`state.visible_messages(messages)` 非空时按钮可用；`state.export_markdown(messages)` 生成 `chat.md`，以 `# 拾光集市客服对话` 开头，按 `## 用户` / `## 助手` 分节，**不导出 system**。演示：完成一轮后点按钮，打开下载的 `chat.md` 核对标题、分节与无 system；清空对话后按钮禁用。

## 失败注入模式

`demo_server.py` 的 `--fail-mode` 只用于教学；`--fail-times` 默认 `1`，表示
**前 1 次聊天请求失败、之后恢复**；`0` 表示持续失败。真实 401 不会自愈，
教学开关只失败一次是为了让你能继续实验。

| 模式 | 行为 | 客户端分类 |
|---|---|---|
| `none` | 正常返回 | — |
| `401` | 401 JSON，`invalid_api_key` | `auth`，不重试 |
| `403` | 403 JSON，`forbidden` | `forbidden`，不重试 |
| `429` | 429 JSON + `Retry-After: 1` | `rate_limited`，可重试 |
| `500` | 500 JSON | `server_error`，可重试 |
| `bad_json` | 200 + `text/html`，非 JSON | 非流式：`not_json`；流式：先按 Content-Type 判为 `not_sse` |
| `bad_shape` | 非流式：200 JSON 缺 content；流式：SSE 事件缺 `choices` | `bad_shape`，不重试 |
| `not_sse` | 200 + `application/json` 的正常回复 | 流式：`not_sse`，页面可降级为整段返回 |
| `timeout` | 先等待 `--timeout-delay`（默认 3 秒）再回复；把 `SHIGUANG_CHAT_TIMEOUT` 调到 1 才会触发客户端超时 | `timeout`，可重试 |
| `cut` | 流式只发前两块，不发结束标记 | `stream_cut`，有文本后不自动重试 |

常用命令：

```powershell
python demo_server.py --port 8768 --delay 0.03 --fail-mode 429 --fail-times 2
python demo_server.py --port 8768 --fail-mode 401 --fail-times 0
python demo_server.py --port 8768 --fail-mode cut --fail-times 0
python demo_server.py --port 8768 --fail-mode not_sse --fail-times 1
python demo_server.py --port 8768 --fail-mode timeout --timeout-delay 3
```

## 重试与配置

- `SHIGUANG_RETRY_MAX`：最多重试次数，默认 `2`（共 3 次尝试）；`0` 表示只发一次。
- `SHIGUANG_RETRY_BASE`：指数退避基数，默认 `0.5` 秒；实际等待 = 抖动后的
  `base × 2^(attempt-1)`，单次封顶 5 秒。
- `SHIGUANG_STREAM`：`1` 流式，`0` 整段返回；用来做对照或手动降级。
- `SHIGUANG_LOG_LEVEL`：`DEBUG/INFO/WARNING/ERROR`。
- 429 的 `Retry-After` 优先于退避计算，但同样封顶 5 秒；服务端要求等更久时，
  页面不会干等，而是按封顶等待后重试。

流式只在**一段文本都没有**时自动重试；一旦页面显示了内容，再自动重试会产生重复文本，
所以保留已到文本、给用户手动重试。非流式回退只用于“0 字已渲染 + `not_sse`/`bad_shape`”，
只降一次，不叠加退避重试；回退失败就直接报错。

## 日志

`logging_setup.py` 输出一行一个 JSON 到 stderr（终端 B）：

```json
{"ts":"2026-12-17T08:00:00.000+00:00","level":"INFO","event":"chat.response","status":200,"stream":true,"latency_ms":820,"ttft_ms":95,"chars_received":86,"stream_completed":true}
```

字段：`event`、`status`、`code`、`retryable`、`attempt`、`wait_ms`、`latency_ms`、
`ttft_ms`、`chars_received`、`stream_completed`、`model`、`host`。日志不记
`messages` 原文、不记 key、不记响应正文；断流事件名是 `stream_incomplete`，
带 `stream_completed=false` 与 `chars_received`，页面另给 `st.warning`。

## 测试与工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
pytest
```

测试全部离线：`demo_server.serve(port=0, fail_mode=..., fail_times=...)` 起临时端口，
覆盖 SSE 解析、429 重试、401 不重试、500 恢复、超时、断流、坏 JSON、坏形状、
非流式回退、配置校验、日志脱敏；流中读超时覆盖 `Timeout` 与 `ConnectionError` 两种形态，
`finish_reason="length"` 覆盖截断。重试测试注入 `sleep_fn` 与 `rng`，不真实等待。

CI：`.github/workflows/ch62.yml`。UI 不跑浏览器自动化；手动清单见 `CHECKLIST.md`。
本机未验证 Ollama、未实跑 macOS/Linux、未触发远端 CI 的项，分别在 `RUNS.md` 与
`review-record/chl26.md` 标“未实跑/未验证”，不要写成已验证。

## 接第 51 章的 Ollama（L2 配置路径）

先确认 Ollama 在跑，并有一个模型：

```powershell
ollama list
```

把 `.env` 改成（base **不要**带 `/v1`；客户端会拼 `/v1/chat/completions`）：

```text
SHIGUANG_CHAT_BASE=http://127.0.0.1:11434
SHIGUANG_CHAT_MODEL=qwen2.5:0.5b
SHIGUANG_CHAT_TIMEOUT=60
```

`qwen2.5:0.5b` 是第 51 章的示例 tag；tag、量化标签与许可证以 `ollama list` 和
模型页为准。首次加载可能超过 10 秒，所以示例把 timeout 调到 60。改完 `.env` 后重启
`streamlit run app.py --server.address 127.0.0.1`，`app.py` 不需要改；`.env` 不会热加载。

**本机状态**：本章代码未在装有 Ollama 的机器上实跑；Ollama 路径按“未实跑/待读者
自测”记录，不写实测读数。已装者跑通一轮后，把模型 tag、首次加载时间与回复风格
写进 `RUNS.md`；未装者保持“未实跑”。

## 文件

| 文件 | 作用 |
|---|---|
| `app.py` | Streamlit 页面：流式渲染、重试可见、错误提示、配置校验、侧栏（重试/重新生成/导出） |
| `state.py` | system prompt、消息列表纯函数、最后一条角色、重新生成与 Markdown 导出 |
| `chat_client.py` | `chat()` 非流式 + `chat_stream()` 流式、分类、退避重试 |
| `errors.py` | `ChatError` 与用户可操作提示 |
| `config.py` | `.env` 读取、流式/重试/日志配置、`validate()` |
| `logging_setup.py` | JSON 行 formatter、`setup_logging()`、`log_event()` |
| `demo_server.py` | 离线教学回放 + 流式 + 失败注入 |
| `tests/` | state/config/errors/logging/client/demo server |
| `RUNS.md` | 运行与未验证记录 |
| `CHECKLIST.md` | 手动 UI 与工程门清单 |

## 排错

| 现象 | 先查什么 | 处理 |
|---|---|---|
| `streamlit` 不是命令 | venv 是否激活 | 用 `.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1` |
| 页面打开但启动即报配置错误 | `.env` 的 base/timeout/model | 按页面列出的问题逐条改；base 不带 `/v1` |
| 发送后没有逐字效果 | 是否加了 `--delay` | `python demo_server.py --port 8768 --delay 0.03`；没有延迟时流式仍然分段，只是太快 |
| 8768 被占用 | 另一个 demo_server/第 61 章备用端口 | `--port 8769`，同步改 `.env` 的 base |
| 8501 被占用 | 另一个 Streamlit | `streamlit run app.py --server.address 127.0.0.1 --server.port 8502` |
| 429 一直失败 | `--fail-times 0` 是持续失败 | 改成 `--fail-times 2` 看“失败→恢复”，或恢复 `none` |
| 401 不重试 | 401 是鉴权错误 | 修 key/端点；重试不会好 |
| 断流后输入框禁用 | 上一条 user 还没有完整回复 | 点侧栏“重试上一条”，或清空对话 |
| 日志里没有用户原文 | 这是设计 | 日志只记分类/状态/计数；不要把原文加回去 |
| Ollama 返回 401/404 | base 是否多写了 `/v1`；tag 是否存在 | base 到端口为止；`ollama list` 对 tag |

## 边界

- 教学回放回复是构造示例，不是模型输出；流式不返回 `usage`，页面不伪造估算；
  非流式路径的 `usage` 是教学估算，不是账单。
- 商品数据沿用案例圣经 §6.1 / 第 60 章 `data.py` 的 SP001–SP008；不新增支付、物流、
  退款、审核规则。
- 页面不显示 key；日志不记录用户原文；不接完整 PII/输出护栏（回链第 60 章）。
- 体验版不支持中途停止生成：单脚本 Streamlit 无法可靠中断进行中的流式循环；断流按不完整状态处理（已到文本保留上屏、不写入历史），刷新/新标签页会丢失当前会话历史。
- 不做鉴权、多用户、持久化、部署、服务端限流、RAG/Agent、评测集；这些在方向 A。
- `st.empty()` 是主线增量渲染；`st.write_stream` 只作工具层/L3 对照，不依赖它的返回值。
