# A6 前端基础

本目录是 A6 的教学代码：用原生 HTML/CSS/JS 写一个浏览器页面，通过 a06 本地静态服务提供的同源代理（`127.0.0.1:8770` → A5 `127.0.0.1:8769`）调用 A5 的接口，离线演示 **页面结构与 DOM、事件、`fetch` 调用与错误信封、加载/失败/取消状态、Session 登录、安全渲染（`textContent` vs `innerHTML`）、SSE 流式接收与 `EventSource.close()`**。

> **教学页面，不是平台真实前端。** 运行时只用 Python 3.12 标准库；不联网、不调用真实模型/外部 API/数据库/云服务、不需要 Docker；CPU-only；不需要 Node/npm 或任何构建工具。
> 只读复用 8 件教学商品（SP001–SP008）与 4 条退换货规则；接口、字段、错误信封、事件字段、Session Cookie 全部只用 A5 已有契约，不新造 API、不新增数据事实/ID/schema/seed/gold。
> 合成账号（`buyer_demo`/`agent_demo`/`ops_demo`/`other_tenant_demo`）、环境变量（`SHIGUANG_AUTH_SECRET`、`SHIGUANG_WEBHOOK_SECRET`、`SHIGUANG_DEMO_PASSWORD`）与口令来自 **A5 README / `.env.example` / `config.json`**；a06 不新增账号或数据。
> `POST /api/v1/consultations` 返回的是 A5 教学桩回复，**不是模型输出**；页面标注“教学桩回复，不是模型输出”。
> A5 `serve` 不启动 worker：经 `serve` 创建的转人工任务会停在 `queued`，真实 SSE 只会收到 `queued` 后 `[DONE]`。为观察逐块渲染，a06 本地提供 **教学演示端点 `GET /api/demo/stream`**（不是 A5 接口或平台接口，不写入案例圣经、不计入平台端点，不经过 `/api/v1/` 代理）。
> **安装工程门依赖（pytest/ruff）需联网一次，装好后运行时离线、无 API key；运行时不需要安装任何第三方包。**
> 本机只验证 Windows + 写作时浏览器；其他浏览器/系统、JS 语法检查（Node 未装时未跑）、完整 CORS/CSRF/token 存储（A9）、TypeScript/React/Vue/构建工具（A7–A9）、静态部署/CDN（A13）均未在本章实现或验证。

## 文件

```text
a06/
├── main.py            # CLI：serve（静态+代理+教学演示流式端点）/ check（静态自检）
├── config.py          # 端口 8770、A5 API base 默认 http://127.0.0.1:8769、演示延迟；只接受本机回环，无密钥
├── serve.py           # ThreadingHTTPServer：静态白名单 + /api/v1 与只读 /openapi.json 代理（逐块流式转发、并行处理、路径校验、502）+ /api/demo/stream 教学演示端点
├── static/
│   ├── index.html     # 语义骨架：header/main/section、登录表单、商品列表、查询、提问、转人工与进度、演示流式、aria-live
│   ├── styles.css     # 最小样式：布局、focus-visible、对比、窄屏单列、overflow-wrap
│   └── app.js         # 原生 JS：DOM 渲染（textContent）、事件委托、fetch 封装/错误信封/AbortController、EventSource/close()、状态对象
├── tests/
│   └── test_a06.py    # pytest：静态服务/路径穿越/代理白名单与头转发/Cookie 转发/SSE 逐块转发/并发/演示端点/静态安全约定
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt   # 仅工程门依赖（pytest、ruff）；运行时只用标准库
├── pyproject.toml / .env.example / .gitignore
```

## 安装与运行（Windows PowerShell）

### 1. 先启动 A5（同源代理目标）

按 A5 的 README 在 `code/shiguang/track-a/a05/` 准备环境并启动（A5 的合成账号口令与签名密钥都在 A5 那边，a06 不复制）：

```powershell
cd code/shiguang/track-a/a05
# 按 A5 README 建 venv、装依赖、准备 .env 或设置 SHIGUANG_AUTH_SECRET / SHIGUANG_WEBHOOK_SECRET / SHIGUANG_DEMO_PASSWORD
python main.py serve --port 8769
```

确认 A5 监听 `http://127.0.0.1:8769`（只绑定回环）。

### 2. 启动 a06（本地静态页面 + 同源代理）

```powershell
cd code/shiguang/track-a/a06
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py serve --port 8770
```

预期输出（节选）：

```text
页面与同源代理只绑定回环地址：http://127.0.0.1:8770/
代理目标 A5：http://127.0.0.1:8769（只代理 /api/v1/ 与只读 /openapi.json）
教学演示端点：GET /api/demo/stream（a06 本地端点，不是 A5 接口或平台接口）
先按 A5 README 启动 A5（8769），再启动本服务；Ctrl+C 停止。
```

浏览器打开 `http://127.0.0.1:8770/`（统一用 `127.0.0.1`，不要混用 `localhost`，否则 Cookie 主机不一致）。

> 启动顺序反了会怎样：a06 仍能启动，但页面请求显示“无法连接服务，请检查 A5 是否已在 127.0.0.1:8769 启动”；按 A5 README 启动 A5 后重新点“加载商品”（或刷新页面）即可恢复。
>
> 页面初始为**未登录**：A5 的 `GET /api/v1/items` 与 `GET /api/v1/items/{item_id}` 要求 `items:read` 权限，未登录返回 401 `unauthenticated`；先登录合成账号，再点“加载商品/查询”。

### 3. 合成账号登录

页面登录表单填 A5 的合成账号与 A5 `.env.example`/README 的本地占位口令（不是真实账号/密码）：

| 合成账号 | 角色 | 用途（构造示例） |
|---|---|---|
| `buyer_demo` | viewer | 只读商品、提问、看 `/me`；无转人工权限 |
| `agent_demo` | support | 以上 + 创建转人工任务、读任务事件流 |
| `ops_demo` | admin | 以上 + `lab:error`（A5 教学端点） |
| `other_tenant_demo` | support | 另一租户（tenant_b），用于 A5 跨租户 404 实验 |

### 命令契约

```powershell
python main.py serve --port 8770            # 默认 A5=http://127.0.0.1:8769；可加 --api-base 与 --demo-delay-ms
python main.py serve --port 8770 --demo-delay-ms 1500  # 教学演示参数：非 SSE 响应延迟 1500ms + 演示流式块间延迟 1500ms
python main.py serve --port 8770 --demo-delay-ms 500   # 演示流式逐块观察常用值
python main.py check                        # 静态自检（结构/安全约定/无外链等），失败返回非 0
```

- `--demo-delay-ms` 是**教学演示参数**：设置后同时作为非 SSE 代理响应延迟与 `/api/demo/stream` 块间延迟；不设置时代理延迟 0、演示流式块间延迟 300ms；不能为负数。它不是 A5 行为、不用于生产。
- `--api-base` 只接受 `http://127.0.0.1:<port>` 或 `http://localhost:<port>`（必须显式带端口、不能带路径/查询串），拒绝外部主机。
- `A06_API_BASE`、`A06_PORT` 从终端环境变量读取（`--api-base`/`--port` 优先）；`.env.example` 只作写法示例，a06 不自动加载 `.env`、也不读取 A5 的密钥。

### 代理与静态服务规则（`serve.py`）

- 只绑定 `127.0.0.1`；使用 `ThreadingHTTPServer`（每请求独立线程），SSE 长连接不会卡住页面其他请求。
- 静态白名单：`/`、`/index.html` → `index.html`（`text/html; charset=utf-8`）；`/styles.css`（`text/css; charset=utf-8`）；`/app.js`（`text/javascript; charset=utf-8`）；其它路径 404。
- 代理白名单：**只放行 `/api/v1/` 前缀与只读 `/openapi.json`**（GET/HEAD）到 A5；其他路径一律 404，不访问 A5。拒绝目录穿越（`..`、反斜杠、编码绕过）、绝对 URI 请求目标（`http://...`、`//...`）、非回环 `Host`。
- 转发请求头：`Accept`、`Authorization`、`Content-Type`、`Cookie`、`Idempotency-Key`、`Origin`、`X-Request-ID`；透传响应头：`Content-Type`、`Set-Cookie`（逐条）、`X-Request-ID`、`Retry-After`、`Location`、`WWW-Authenticate`、`Cache-Control`、`X-Accel-Buffering`；过滤 hop-by-hop 头（`Connection`、`Transfer-Encoding` 等）。
- 对 `text/event-stream` 响应逐块 `read1` + `write` + `flush`（不缓冲完整响应）；每块前后用 `_client_disconnected()`（`select` 就绪 + `recv(1, MSG_PEEK)` 读到 EOF）探测客户端是否已断开，断开即返回 499 并在 `finally` 中关闭上游连接。
- 上游不可达（A5 未启动/连接被拒）→ 返回 502 `{"error": {"code": "upstream_unavailable", "message": "无法连接 A5 服务…"}}`，页面显示说明，不是 500 traceback。
- 代理不改写 A5 的错误信封；访问日志只记 `method/path/kind/status/latency_ms`，不记 Cookie/Authorization/请求体/响应体。
- **教学演示端点 `GET /api/demo/stream`**：由 a06 本地生成 4 块 `data: {"stream":"demo","seq":N,"text":"..."}` 后发 `data: [DONE]`，块间延迟由 `--demo-delay-ms` 控制（默认 300ms）；不挂 `/api/v1/` 前缀、不转发 A5、不是 A5 接口或平台接口、不写入案例圣经、不计入平台端点。

### 页面行为口径

- **安全渲染**：接口返回文本（商品标题、教学桩回复、错误 `message`）与用户输入一律 `textContent`/`createElement`；`app.js` 不出现 `.innerHTML`、`eval`、`new Function`、内联事件；不引外部 CDN/字体/脚本；页面有“安全渲染对照（本机教学）”区块（`onTextDemoSubmit`），把输入文本用 `textContent` 写进 `#text-demo-output`，可临时改成 `innerHTML` 对照。
- **加载/失败/取消**：`fetch` 用 `async`/`await`（Promise）封装为 `apiFetch()`；区分 `res.ok`、HTTP 错误信封、网络错误、`AbortError`、2xx 但非 JSON（`invalid_json`）；加载中 `aria-busy="true"` + 按钮禁用；取消用 `AbortController`，取消后显示“已取消本次请求”而非失败；失败后重新点“加载商品/查询”再次发起（没有单独的一键重试按钮）。
- **商品接口需登录**：A5 `GET /api/v1/items` 与 `GET /api/v1/items/{item_id}` 要求 `items:read` 权限，未登录返回 401 `unauthenticated`；页面初始未登录，需先用合成账号登录再加载商品/查询。
- **错误文案**：展示 A5 错误信封的 `code`/`message`/`details`（字段路径）/`request_id`，不显示堆栈；429 时 `apiFetch` 把响应头 `Retry-After` 写入 `error.retry_after`，状态区显示“等待 N 秒后再试”；500 显示 A5 的通用 `message` 与 `request_id`。
- **401 全局处理**：业务接口（除 `/api/v1/auth/*`、`/api/v1/me`）返回 401 时，`apiFetch` 调 `handleUnauthorized()`：`applySession(null)` 清会话引导、禁用转人工按钮，并提示：此前未登录显示“请先登录”，已登录会话过期显示“会话已失效，请重新登录”；对应操作区同时显示错误信封。
- **登出清页面状态**：`POST /api/v1/auth/logout` 成功后调 `resetPageState()`：关闭 `state.sse`/`state.demoEs`、取消进行中的 `AbortController`、清空商品列表/教学桩回复/`job-summary`/`sse-events`/`demo-events`/文本对照输出与各状态区（商品状态区 `items-status` 重置为“尚未加载”并复位 `aria-busy`），并重置按钮，再 `applySession(null)`。
- **登录与 Cookie**：`POST /api/v1/auth/session` 登录，A5 下发 `HttpOnly`/`SameSite=Lax` 的 `a05_session` Cookie；页面不读 `document.cookie`、不存 token、不把 token 拼进 URL 或 `localStorage`；`GET /api/v1/me` 确认角色；viewer 的“创建转人工”按钮被禁用并给出提示（只是界面引导，服务端 403 仍是最终防线）。
- **SSE**：先 `POST /api/v1/escalations`（带 `Idempotency-Key`，8–64 位）拿 202 + `job_id`，再 `EventSource("/api/v1/jobs/" + encodeURIComponent(job_id) + "/events")`；同源 `EventSource` 自动携带 Cookie；`onmessage` 解析事件 JSON（`job_id/request_id/seq/status/attempts/wait_ms?/error_code?`），**收到 `data: [DONE]` 或终态（`succeeded`/`failed`）后调用 `close()`**，否则浏览器按事件流约定自动重连会反复推送 `queued`；`EventSource` 不暴露 HTTP 状态码，未登录/会话过期只体现为 `onerror`/连接失败，页面靠 `onerror` 与 `/api/v1/me` 提示重新登录；错误不再用 `EventSource` 的自动重连“猜”状态。
- **A5 真实 SSE 边界**：A5 `serve` 不启动 worker，所以真实转人工事件流只会收到 `queued` 后 `[DONE]`；`running/retrying/succeeded/failed` 状态由 A5 的 `demo-jobs`/测试驱动（见 A5 README），本章不修改 A5 行为。
- **教学演示流式**：点“开始演示流式”直接 `new EventSource("/api/demo/stream")`（不生成 `Idempotency-Key`、不调 `/api/v1/escalations`、没有 `job_id`），观察逐块渲染、`[DONE]` 后自动 `close()`；端点已标注“教学演示端点，不是 A5 接口或平台接口”。

### 静态自检（`python main.py check`）

检查项：静态文件存在；`index.html` 含 `lang="zh-CN"`、`<meta charset>`、viewport、`<label for>` 关联、所有 `<button>` 有 `type`、`aria-live="polite"` 状态区、引用 `/styles.css` 与 `/app.js`；无内联事件属性（`onclick` 等）、无内联 `<script>`、HTML/CSS/JS 无外部 `http(s)://` 资源；`app.js` 不把数据写入 `.innerHTML`、不用 `eval`/`new Function`、不出现 `token=`、不用 `localStorage/sessionStorage`、用 `textContent`、用 `encodeURIComponent`、使用 `EventSource` 与 `close()`、使用 `AbortController`、无 `sk-...` 样式密钥串；页面标注“教学演示”“教学桩”。静态检查只是最低防线，不替代浏览器人工验收与后续章的类型/静态分析。

### 工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
python main.py check
```

pytest 全部离线：测试内起标准库假上游（临时回环端口），不依赖真实 A5、真实浏览器或外网；SSE 与并发测试使用短延迟事件（毫秒级），不依赖秒级等待。浏览器行为列手工验收并写入 `RUNS.md`。

### 工程状态

- 2026-12-24 草稿、首轮与第 2 轮修改：命令实跑记录见 `RUNS.md`（第 1 轮调度方实跑 pytest 为 1 failed / 27 passed，失败项 `test_sse_client_disconnect_closes_upstream`；第 2 轮已加 `_client_disconnected()`，修复后的工程门待调度方复跑回填）。
- `node --check static/app.js` 需本机 Node；未装 Node 或未跑时在 `RUNS.md` 记“未跑”。
- 浏览器手工验收（Windows + 写作时浏览器）与 macOS/Linux、其他浏览器、远端 CI：待调度方/读者按 `RUNS.md` 清单实跑，未验证。

## 已知边界与未验证

- 本章不做：TypeScript（A7）、React/Vue/组件化/状态管理/hooks/路由/Next.js/SSR（A8）、完整 CORS 配置与跨域凭据、CSRF 完整方案与 token 存储取舍、文件上传、前端测试框架（Vitest/Playwright）、完整可访问性自动化检查、SSE vs WebSocket 取舍（A9）、构建工具/打包/静态部署/CDN/HTTPS/反向代理（A13）、PWA/Service Worker/WebSocket/Web Components/CSS 框架/动画。
- 不重讲基础册第 59 章 HTTP 方法/状态码分族/JSON 语法/SSE 原始报文/CORS 基础、第 62 章错误分类与重试退避、第 61 章 Streamlit、A4 护栏实现、A5 服务端实现。
- a06 不是平台真实前端，不是生产级代理（只限本机回环、只放行 `/api/v1/` 与 `/openapi.json`、无 TLS、无认证本身）；真实项目需要构建工具、框架、CORS 配置、HTTPS、内容安全策略与自动化前端测试（见 A7–A9、A13）。
- 演示端点 `/api/demo/stream` 是 a06 本地教学演示端点，不是 A5 接口或平台接口；A5 实际 SSE 只有 `queued → [DONE]`。
