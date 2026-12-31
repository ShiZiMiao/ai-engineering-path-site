# A9 代码评审清单（逐项“看什么 / 本章样例 / 不合格示例”）

> 用法：提交联调代码前逐项过一遍，把结论写进 `review-record.md`。
> 清单用本章 `a09` 的代码作合格样例；不合格示例是“反例”，不要照抄。
> AI 生成代码的评审口径沿用基础册第 15 章（审查 AI 代码）与第 13 章（工程规范）。

## 1. 契约

- **看什么**：路径、方法、字段、错误码是否与 A5 对齐；有没有新增未登记的接口或字段；契约漂移有没有被检查发现。
- **本章样例**：`fixtures/api-contract.json` 只读抄录 A5 `schemas.py`/`app.py`；`check_integration.py` 用 `ast` 比对模型字段、正则提取路由，并**双向**发现“A5 多了未登记模型/路由”；`frontend/src/contract.ts` 只引用契约常量。
- **不合格示例**：mock 响应里多返回一个 `priceYuan` 字段，契约清单与 A5 都没登记。

## 2. 认证与授权

- **看什么**：受保护端点是否都校验身份；角色/租户边界是否只由服务端决定；前端禁用是否只是界面引导。
- **本章样例**：`mock_server.py` 的 `authenticate` 对 `/api/v1/me`、`/api/v1/items`、`/api/v1/consultations`、`/api/v1/mock/uploads` 都校验；`MOCK_PRINCIPAL` 是构造主体；A5 的 RBAC 仍是最终防线。
- **不合格示例**：mock 先校验 `Origin` 就放行，把 CORS 当鉴权；前端把“禁用按钮”当作权限控制。

## 3. 凭据与存储

- **看什么**：token 是否只在内存 / `HttpOnly` Cookie；是否进 URL、`localStorage`、`sessionStorage`、日志；Cookie 属性是否齐全；401 是否清理并提示。
- **本章样例**：`frontend/src/auth.ts` 用模块级内存变量；`onUnauthorized` 清 token 并给两种提示；`loginWithSession`/`logout` 消费 A7 表单与接口类型；`check_integration.py` 扫 `localStorage`/`sessionStorage`/`token=`。
- **不合格示例**：`localStorage.setItem("token", res.access_token)`；`/?token=...`；错误响应体里回显 token。

## 4. 跨源（CORS）

- **看什么**：允许来源是否显式列表；是否回显 `Origin` 并带 `Vary: Origin`；是否误用 `*` 与凭据同用；预检拒绝时是否不发 `Access-Control-Allow-Origin`。
- **本章样例**：`fixtures/cors_config.json` 的 `allow_origins` 只列 `http://127.0.0.1:8770`；`cors.py` 的 `validate_cors_config` 拒绝 `*`+凭据；`mock_server.py` 的 `do_OPTIONS` 拒绝来源返回 403 且无 ACAO。
- **不合格示例**：`Access-Control-Allow-Origin: *` 同时 `Access-Control-Allow-Credentials: true`；缓存里不放 `Vary: Origin`。

## 5. 环境与密钥

- **看什么**：`.env` 是否被忽略；`.env.example` 是否只放占位；前端 `VITE_` 是否只放公开配置；有无真实密钥样式串。
- **本章样例**：`.gitignore` 含 `.env`；`.env.example` 是 `local-demo-mock-token` 占位；`frontend/src/env.ts` 只读 `VITE_API_BASE`；`check_integration.py` 扫描疑似密钥。
- **不合格示例**：把 `SHIGUANG_AUTH_SECRET` 改成 `VITE_SHIGUANG_AUTH_SECRET`；把 `.env` 提交进仓库；`config.py` 打印 token。

## 6. 上传

- **看什么**：字段、类型、大小、文件名校验前后端是否都有；mock 是否落盘；生产边界是否留白到 A17。
- **本章样例**：`upload.py` 的 `ALLOWED_TYPES`/`MAX_UPLOAD_BYTES`/`clean_filename`；`frontend/src/upload.ts` 的 `validateUpload`；返回 `stored: false`；`check_integration.py` 检查无写盘调用。
- **不合格示例**：只按扩展名校验；`open("uploads/" + filename, "wb").write(...)`；把 mock 端点写进 A5 契约。

## 7. 测试与证据

- **看什么**：单元 / 集成 / E2E 是否各司其职；未运行项是否如实标注；断言是否测行为而不是锁死实现。
- **本章样例**：`frontend/tests/unit/` 6 个 Vitest 源码测行为（含消费 A8 `apiFetch` 的 `client.test.ts` 与渲染 A8 组件的 `components.test.tsx`）；`fullstack.spec.ts` 一条 E2E 用 `getByRole`/`getByLabel`、无 `waitForTimeout`；`tests/test_mock_api.py` 可离线跑；`RUNS.md` 把前端测试标“未运行”。
- **不合格示例**：把 `pytest` 通过写成“Vitest/Playwright 已通过”；用 `page.waitForTimeout(5000)` 凑稳定；断言快照锁死 HTML。

## 8. 可访问性

- **看什么**：标签、键盘、焦点、错误播报、对比度清单是否走过；是否只靠颜色表达状态。
- **本章样例**：`ACCESSIBILITY_CHECKLIST.md` 六项 + 结论表；A6/A8 只读抽查点。
- **不合格示例**：新表单输入只有 `placeholder` 没有 `<label>`；错误只变红不写文字。

## 9. 边界与文档

- **看什么**：是否把未验证项写成已通过；是否改动了其他章 / 既有代码 / 数据事实；是否新增平台字段或规则。
- **本章样例**：`README.md` 与 `RUNS.md` 明确不改 A5/A6/A7/A8；mock 端点只在 `mock_only_endpoints`；`DATA_CARD.md` 标注构造示例。
- **不合格示例**：为了演示上传回头改 A5 加路由；把 mock 商品写进案例圣经。

## 10. AI 生成代码复核

- **看什么**：是否有 `review-record.md`；人工核对了哪些项；未运行项与残余风险是否写明。
- **本章样例**：`review-record.md` 记录核对项与未运行项。
- **不合格示例**：只写“AI 已检查，无问题”而没有核对记录；未运行项被省略。

## 评审结论模板（填进 `review-record.md`）

| # | 项 | 结果（通过 / 待修 / 未检查） | 备注 |
|---|---|---|---|
| 1 | 契约 | | |
| 2 | 认证与授权 | | |
| 3 | 凭据与存储 | | |
| 4 | 跨源 | | |
| 5 | 环境与密钥 | | |
| 6 | 上传 | | |
| 7 | 测试与证据 | | |
| 8 | 可访问性 | | |
| 9 | 边界与文档 | | |
| 10 | AI 代码复核 | | |
