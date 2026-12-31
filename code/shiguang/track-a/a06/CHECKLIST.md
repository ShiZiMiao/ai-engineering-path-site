# A6 交付检查清单（CHECKLIST）

## 结构与口径

- [x] 正文：`book/track-a/06-frontend-basics.qmd`，H1 `# 前端基础`（不写章号）
- [x] 前置：A5；基础册第 59、62 章；第 17 章（async/await 小节必读）；建议回读第 60、61 章
- [x] 下一章问题指向 A7《TypeScript 基础》
- [x] 概念簇 3 个：C-A6-1 页面结构、可访问性与 DOM、事件；C-A6-2 `fetch` 调用、最小接口约定、同源代理与安全渲染；C-A6-3 SSE 流式接收与加载、错误状态
- [x] 只使用 A5 已有接口、字段、错误信封、事件字段、Session Cookie、`/openapi.json`；不新造 API；不新增案例事实
- [x] 内容边界按全书方案 §3.3 第 6 条：HTML/CSS/JS 最小必要（含读懂本章代码所需的 `const`/`let`、对象/数组、箭头函数、`async/await`）、DOM、事件、`fetch`、SSE；多出的部分只在最小必要范围内出现并回链（TypeScript/组件化与状态 → A7/A8；完整 CORS/CSRF/token 存储/前端测试/完整可访问性检查/SSE vs WebSocket → A9；打包与静态部署 → A13），不展开成独立教学块
- [x] 图片放 `book/track-a/assets/images/a06/`，浅/深成对；Mermaid 用 `{mermaid}` + `flowchart-v2`
- [x] 未改主 `book/_quarto.yml`、未改 `_quarto-publish.yml`、未写 `published.txt`

## 代码与测试

- [x] 运行时只用 Python 3.12 标准库；`requirements.txt` 仅含 pytest/ruff 工程门依赖
- [x] a06 本地服务只绑定 `127.0.0.1:8770`；`ThreadingHTTPServer` 并行处理
- [x] 代理只放行 `/api/v1/` 与只读 `/openapi.json`；拒绝其他路径、目录穿越、绝对 URI、非回环 Host、非回环 `--api-base`
- [x] SSE 逐块流式转发（`read1` + `write` + `flush`），不缓冲完整响应；客户端断开通过 `_client_disconnected()`（`select` + `MSG_PEEK` 探测 EOF）关闭上游连接
- [x] 教学演示端点 `/api/demo/stream` 在 a06 本地处理、不走 `/api/v1/` 前缀、不转发 A5，并在正文/README/RUNS 标注“教学演示端点，不是 A5 接口或平台接口”
- [x] 页面 `textContent` 渲染接口与用户输入；`app.js` 无 `.innerHTML`、`eval`、`new Function`、内部事件；HTML 无内联脚本/事件；无外部 CDN/字体；含“安全渲染对照（本机教学）”文本区（`onTextDemoSubmit`）供 `textContent` 与临时 `innerHTML` 对照
- [x] 加载中/空/失败/取消（`AbortController`）；失败后可重新点“加载商品/查询”再次发起（无单独一键重试按钮）；错误信封展示 `code/message/details/request_id`，429 显示 `Retry-After` 等待秒数；2xx 非 JSON 按 `invalid_json` 处理
- [x] 商品接口需登录：未登录 `GET /api/v1/items` 与 `GET /api/v1/items/{item_id}` 返回 401；测试假上游同样未带 Cookie/Authorization 返回 401
- [x] 业务接口 401：`apiFetch` 调 `handleUnauthorized()` 清会话引导，首次未登录提示“请先登录”、会话过期提示“会话已失效，请重新登录”；`/api/v1/auth/*` 与 `/api/v1/me` 不触发该提示
- [x] Session 登录/登出：登出成功调 `resetPageState()` 关闭 `state.sse`/`state.demoEs`、取消进行中的请求、清空商品/回复/`job-summary`/`sse-events`/`demo-events`/文本对照输出、把 `items-status` 重置为“尚未加载”并重置按钮；`HttpOnly` Cookie 不读 `document.cookie`、不把 token 放 URL/`localStorage`
- [x] `EventSource`：自动同源 Cookie、`[DONE]`/终态 `close()`、`onerror` 处理、不暴露 401 状态码说明、A5 `serve` 无 worker 边界写明；转人工与演示流式两条入口在正文与 Mermaid 中分开
- [x] pytest 覆盖静态服务、路径穿越、代理白名单、头/Cookie 转发（含 `Authorization` 转发）、未登录商品 401、访问日志脱敏、SSE 逐块转发与断开关闭上游、并发、演示端点、静态安全约定
- [x] `main.py check` 静态自检实现
- [x] CI：`a06` 加入 `track-a.yml` 依赖安装与 lint/format/compile/test 循环，步骤名改 A1–A6
- [x] `book/track-a/_quarto.yml` 加入 06 供本地预览；未改 `_quarto-publish.yml`（发布配置暂不含 06，CI 的 Quarto 渲染未覆盖 A6，待主编批准发布接线后再加）

## 待实跑/未验证（不得写成已完成）

- [ ] `pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python main.py check` 实跑结果回填 `RUNS.md`（第 3 轮修正 `test_sse_client_disconnect_closes_upstream` 的 `response.close()`；修复后结果待调度方复跑，不写成已通过）
- [ ] 浏览器手工验收 20 项回填 `RUNS.md`（待调度方实跑）
- [ ] `node --check static/app.js`（未装 Node 记未跑）
- [ ] `--demo-delay-ms` 演示参数实跑记录
- [ ] `quarto render book/track-a` 预览验证（若条件允许）
- [ ] macOS/Linux、其他浏览器、远端 CI：未验证
