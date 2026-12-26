# A6 Review Record（AI 生成代码审查记录）

> 状态：第 4 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-a`（见 `RUNS.md`）。

## 意图

为 A6《前端基础》提供可离线复跑的教学代码：原生 HTML/CSS/JS 页面 + a06 本地静态服务与 A5 同源代理（并行、逐块流式转发 SSE）+ 教学演示流式端点 `/api/demo/stream` + pytest 测试 + 静态自检，配套 README/DATA_CARD/RUNS/CHECKLIST。

## 改动

- 新增 `config.py`：端口/API base/演示延迟配置；只接受本机回环 `--api-base`，无密钥。
- 新增 `serve.py`：`ThreadingHTTPServer` 静态白名单 + `/api/v1/` 与只读 `/openapi.json` 代理（头/Cookie 转发、逐块流式转发 SSE、路径与 Host 校验、502 上游失败）+ `/api/demo/stream` 本地教学演示端点。
- 新增 `main.py`：`serve` / `check` 两个子命令。
- 新增 `static/index.html`、`static/styles.css`、`static/app.js`：语义骨架、最小样式、DOM/事件委托/fetch/AbortController/EventSource/close()/textContent 渲染。
- 新增 `tests/test_a06.py`：标准库假上游 + 离线测试。
- 第 1 轮修改：`app.js` 的 `apiFetch` 对 2xx 非 JSON 返回 `invalid_json` 错误、429 把响应头 `Retry-After` 写入 `error.retry_after` 并显示“等待 N 秒后再试”、业务接口 401 调 `handleUnauthorized()` 清会话并在登录状态区提示重新登录、对 `data` 为 null 的响应做格式保护；假上游改为未带 Cookie/Authorization 对商品接口返回 401（与 A5 一致）；测试补 `Authorization` 转发、未登录商品 401、访问日志不含 Cookie/Authorization、SSE 断开关闭上游；SVG 把 `render()`/“重试按钮”表述改为 `state` 对象+局部渲染/再次发起；正文与 README/RUNS/CHECKLIST 同步。
- 第 3 轮修改：`tests/test_a06.py` 的 `test_sse_client_disconnect_closes_upstream` 在 `finally` 中先 `response.close()` 再 `conn.close()`（释放 HTTPResponse 持有的客户端 socket 引用，使连接真正断开、服务端 `_client_disconnected()` 能读到 EOF）；`static/app.js` 的 `resetPageState()` 补 `setStatus(el("items-status"), "尚未加载")`（同时复位 `aria-busy`），登出后 `items-status` 不再保留“已加载 8 件商品”或旧 401；正文 §5、`README.md`、`CHECKLIST.md` 同步。
- 第 2 轮修改：`serve.py` 新增 `_client_disconnected()`（`select` + `MSG_PEEK` 探测客户端 EOF），`_stream_upstream_response` 每块前后探测并在断开时返回 499、由 `finally` 关闭上游，修复 `test_sse_client_disconnect_closes_upstream`；`app.js` 的 `handleUnauthorized()` 区分首次未登录（“请先登录”）与会话过期（“会话已失效，请重新登录”），`onLogoutClick()` 成功时调新增的 `resetPageState()` 关闭 `state.sse`/`state.demoEs`、取消请求、清空列表/回复/`job-summary`/`sse-events`/`demo-events`/文本对照输出并重置按钮；`index.html`/`app.js` 新增“安全渲染对照（本机教学）”文本区（`onTextDemoSubmit`）供 `textContent` 与临时 `innerHTML` 对照；正文补 §2 最小 HTML/CSS 片段、§3 `new Set`/`Object.assign`/`forEach`/`map`/`window.crypto`/IIFE 说明、§4 422/429 精确步骤与 DevTools 用法、Mermaid 演示分支单独解析节点、必做 2/3/4/5 行号与分段名；RUNS/CHECKLIST 记录第 1 轮 pytest 1 failed / 27 passed 与第 2 轮修复待复跑。
- 新增 `requirements.txt`、`pyproject.toml`、`.env.example`、`.gitignore`、文档。

## 我跑了什么

- 第 1、2 轮调度方实跑：`python -m pytest -q` 均为 **1 failed / 27 passed**（`test_sse_client_disconnect_closes_upstream` 失败）；第 2 轮 `main.py check` 26/26、`ruff` 通过（据试读记录）。本代理第 3 轮无执行环境：`python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python main.py check` 修复后结果均**待调度方实跑**，本记录不声称已跑。
- 计划由调度方/读者执行：上述命令，以及 README/RUNS 中的浏览器手工验收清单（20 项）。
- `node --check static/app.js`：未跑（本机未装 Node/未执行）。

## 我查了什么

- 接口字段、错误信封、事件字段、Session Cookie 名称（`a05_session`）、`Idempotency-Key` 规则（8–64 位）、202 响应形状与 `Location` 头、SSE 事件字段（`job_id/request_id/seq/status/attempts/wait_ms?/error_code?`）与 `[DONE]`，逐条对照 A5 `app.py`/`schemas.py`/`jobs.py`/`auth.py`/`rbac.py`/`rate_limit.py`/`README.md`。
- 第 1 轮核对：A5 `GET /api/v1/items` 与 `/{item_id}` 依赖 `require_permission("items:read")`，未登录 401 `unauthenticated`/“缺少认证凭证”；A5 429 message 为“请求过于频繁，请稍后重试”并带 `Retry-After`；A5 403 为“当前角色无权执行该操作”；A5 401 会话无效为 `invalid_token`/“会话无效或已过期”。
- 第 2 轮核对：A5 `ValidationDetail.loc` 用 `.` 连接（422 字段显示为 `body.item_id`）；A5 `config.json` 的 `rate_limits`：default 60/60s、`/api/v1/consultations` 30/60s、`/api/v1/escalations` 20/60s；A5 `errors.py` 422 message 为“请求参数校验失败”、code `validation_error`。
- 端口：A5 8769、a06 8770，避开基础册 8765–8768。
- 静态检查规则与 `app.js` 实际写法一致（无 `.innerHTML`、无 `eval`、无 `localStorage`、无 `token=`、无外部 URL）。
- 代理白名单只含 `/api/v1/` 与只读 `/openapi.json`；`/api/demo/stream` 不走该前缀，不会被转发 A5。
- 正文/任务书提到 `data-role='status'` 已删除（实际页面用 `id` + `getElementById`）；`render()` 统一渲染的说法已改为实际的 `state` 对象 + `renderItems()` + `setStatus()`/`setText()`/`appendEventLine()`；演示流式与转人工在 Mermaid 中分两条入口。
- 未跨目录 import A5；未修改 A5 代码/文档；未新增账号或数据事实；未改案例圣经。

## 发现

- 无幻觉 API：全部使用 Python 3.12 标准库（`http.server`、`http.client`、`threading`、`urllib.parse`）与浏览器原生 API（`fetch`、`EventSource`、`AbortController`、DOM）。
- 已知限制：浏览器行为未自动化（无 Playwright），靠手工验收清单；静态自检只是最低防线，不替代 A7/A9 的类型检查与前端测试。
- 演示端点 `/api/demo/stream` 是 a06 本地教学演示端点，不是 A5 接口或平台接口；真实 SSE 仍走 A5 代理。

## 结论

代码按任务书与裁决起草完成；待调度方/读者实跑测试与浏览器验收并回填 `RUNS.md` 后确认。

## 残余风险

- 未实跑前，测试与浏览器行为存在未发现缺陷的风险；`RUNS.md` 如实标“待回填/未跑”。
- A5 真实 SSE 只有 `queued → [DONE]`（`serve` 不启动 worker），页面完整状态机需配合 A5 `demo-jobs` 理解，本章未修改 A5。
- 其他浏览器/系统、真实 HTTPS/生产代理、完整 CORS/CSRF 不在本章范围。
