# A9 数据与边界说明（DATA_CARD）

## 1. 数据来源（只读复用，不新增）

- **A5 契约（只读对照，不修改）**：`code/shiguang/track-a/a05/app.py` 的路由、`schemas.py` 的模型字段、`errors.py` 的错误信封与错误码、`config.json` 的合成账号口径、`.env.example` 的 `SHIGUANG_*` 环境变量名；`fixtures/api-contract.json` 是只读抄录，不是 OpenAPI 生成文件。
- **商品口径**：只读复用 8 件教学商品 `SP001–SP008`（`item_id/title/price/condition/category/price_yuan`）；`SP007` 的 `price` 为“面议”、`price_yuan` 为 `null`。`SP999` 是构造的不存在编号，不是平台商品。`fixtures/items.json` 是 8 件商品的构造夹具副本，不是数据集、不计数、不当 gold、不改案例圣经。
- **A6 表单与页面口径（只读对照，不修改）**：`a06/static/index.html` 的 `username`、`password`、`item_id`、`question` 与标签文案；`a06/static/app.js` 的 `apiFetch`、401 两种提示、EventSource 关闭与 `textContent` 安全渲染。
- **A8 口径（只读对照）**：组件、fixtures、`check_components.py` 的文本级检查边界与未运行项记录方式；`frontend/src/a8/` 是 A7 四个类型文件与 A8 `endpoints`/`guards`/`client`/三个组件的只读副本，检查器与 `a08/` 逐文件比对一致，不改 A7/A8。
- **构造夹具**：`fixtures/api-contract.json`、`fixtures/cors_config.json`、`fixtures/items.json`、`fixtures/upload_cases.json` 均为构造夹具/静态配置，不是真实服务响应或数据集；`upload_cases.json` 只有元数据，不含真实文件内容。

## 2. 合成账号、mock 令牌与密钥

- `mock_server.py` 的 `MOCK_PRINCIPAL`（`buyer_demo`/`viewer`/`tenant_a`）与 `mock-session-constructed` 是**构造 mock 主体/会话**，复用 A5 合成账号口径，不代表真实账号；教学 mock 登录只认 `buyer_demo` 与 `.env.example` 同款本地占位口令 `password`；`A09_MOCK_AUTH_TOKEN` 是本地占位令牌（`.env.example` 的 `local-demo-mock-token`），不是真实密钥。
- `.env` 在 `.gitignore` 中、不入库（本机 `.env` 可按 README 复制 `.env.example` 生成，检查仍应通过），仓库只留 `.env.example` 占位；不复制 A5 的 `SHIGUANG_AUTH_SECRET`/`SHIGUANG_WEBHOOK_SECRET`，不包含真实密钥、口令或 PII。
- token 只存模块级内存变量，不触碰 `localStorage`/`sessionStorage`，不放进 URL/查询串；`check_integration.py` 扫描验证。

## 3. 离线检查与工具链边界

| 项 | 口径 |
|---|---|
| `check_integration.py` / `main.py check` | Python 标准库检查：以**文本/结构级**为主，另对 CORS 响应头函数（`preflight_headers`/`actual_headers`）与上传 `handle_upload` 做小段行为调用；查文件、契约与 A5 **双向**只读对照、CORS 配置、鉴权/存储口径（含登录/登出）、上传校验与不落盘、环境变量、Vitest/Playwright 源码结构与 A8 只读副本比对、清单、无 WebSocket 实现、无密钥；**不是 TypeScript 编译器、不是 Vitest/Playwright 运行器、不是 axe 扫描、不启动浏览器** |
| `frontend/tests/unit/`（Vitest 源码） | 可检查源码；**未运行**（未安装 Node 前端依赖）；不是已通过结果 |
| `frontend/tests/e2e/fullstack.spec.ts`（Playwright 源码） | 一条主流程源码；**未运行**（未安装 Playwright/浏览器、未启动 A5/A6） |
| `tests/test_mock_api.py` / `tests/test_a09.py` | 离线可运行（pytest）；临时端口 + 标准库 `http.client`，不依赖外部网络 |
| `frontend/package.json` / `frontend/tsconfig.json` | 可选工具链声明；固定主版本、不写 `latest`；不提交 `node_modules/`、`package-lock.json`、`test-results/`、`playwright-report/` |
| 运行时校验 | 输入校验仍由服务端负责：mock 与 A5 的 Pydantic/校验返回 422；前端校验只做提前提示 |
| 真实联调 | mock 只读对照 A5 契约，不启动 A5；A5+A6 的真实联调由 `fullstack.spec.ts` 源码描述，未运行 |

## 4. 测试与口径

- `test_a09.py` 用 `tmp_path` 复制项目做正反例（契约字段漂移、缺契约端点、A5 新增未登记路由/模型、CORS 加 `*`、缺 `expose_headers`、删 `actual_headers` 的 `Vary`、`.env` 未忽略、复制 `.env` 后仍通过、token 进 `localStorage`、删上传大小条件、类型白名单加 `text/plain`、上传写盘、删 E2E 提问步骤、`waitForTimeout`、缺 E2E、A8 只读副本漂移、`latest` 版本、WebSocket 实现、缺可访问性项、密钥样式串）；找不到 A5 源文件时跳过并标原因。
- `test_mock_api.py` 覆盖契约（8 件商品、`SP007` null、`SP999` 404、`SP` 格式 422）、错误信封与 `request_id`（含上传 422 与响应头一致）、鉴权 401、教学 mock 登录/登出（含 Cookie 属性与 `Max-Age=0`）、CORS 预检允许/拒绝/`Vary`、上传 201/422/不落盘、集成流程、配置校验（含拒绝 `::1`）。
- 所有读数是本机合成读数/教学样例读数，不是生产结论，不是模型评测。
- 未运行项（Vitest、Playwright、浏览器、`npm install`、`tsc`、axe、真实 CORS 浏览器走查、CI/CD、部署、对象存储）记录在 `RUNS.md` 与 `CHECKLIST.md`，不写成通过。
