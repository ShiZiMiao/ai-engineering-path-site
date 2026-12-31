# A9 交付检查清单（CHECKLIST）

## 结构与口径

- [x] 正文：`book/track-a/09-fullstack-integration.qmd`，H1 `# 全栈联调`（不写章号）
- [x] 前置：A5–A8；下一章问题指向 A10《成本与延迟》
- [x] 概念簇 3 个：C-A9-1 契约、跨源与身份；C-A9-2 文件上传与实时通道取舍；C-A9-3 联调测试与质量门；每簇均有类比（门禁与通行证；快递收件与对讲机；验收流水线）
- [x] 内容边界按全书方案 §3.3 第 9 条十项写全：API 契约（§2）、CORS（§3）、鉴权令牌（§4）、文件上传（§5）、环境变量（§2）、代码评审（§8）、前端测试 Vitest + Playwright（§7）、API/集成/E2E 测试（§7）、可访问性检查（§8）、SSE vs WebSocket 取舍（§6）
- [x] 不写平台产品教程、不写就业承诺、不新增数据事实
- [x] 离线是唯一验收路径；不安装 Node/浏览器；Vitest/Playwright/浏览器/axe 标“未运行”，不写成通过
- [x] 图片放 `book/track-a/assets/images/a09/`，正文写 `assets/images/a09/...`，浅/深成对；另有 1 张 Mermaid
- [x] 2 对深浅 SVG + 1 张 Mermaid；不做动画
- [x] 正文不写内部案例编号、方向名、裸章号；跨章用 A5–A8/A10/A12/A13/A17，基础册用“基础册第 N 章”

## 代码与测试

- [x] 契约：`fixtures/api-contract.json` 只读抄录 A5 模型/端点/错误码；`check_integration.py` 用 `ast`/正则**双向**对照（A5 多了未登记路由/模型也失败）；mock 上传端点只在 `mock_only_endpoints`
- [x] CORS：`fixtures/cors_config.json` 显式来源白名单、无 `*`；`cors.py` 预检与实际响应头、`Vary: Origin`、拒绝 `*` + 凭据；`mock_server.py` 的 `OPTIONS`；检查器对 `cors.py` 做行为调用（删 `Vary` 即失败）
- [x] 鉴权：`mock_server.py` 支持 Bearer 与 Cookie `a05_session=mock-session-constructed`，401 `unauthenticated`/`invalid_token`，教学 mock `POST /api/v1/auth/session`（只认 `buyer_demo`/`password`）与 `POST /api/v1/auth/logout`；`frontend/src/auth.ts` 内存 token、`credentialsMode`、两种 401 提示、`loginWithSession`/`logout` 消费 A7 表单与接口类型
- [x] 上传：`upload.py` 字段/类型/1 MiB/文件名/空文件校验，不写磁盘；`stored: false`；错误信封 `request_id` 取本次请求、与 `X-Request-ID` 一致；检查器对 `handle_upload` 做行为调用（删大小条件/加 `text/plain` 即失败）；`frontend/src/upload.ts` `validateUpload` + `FormData` 不手设 `Content-Type`；对象存储归 A17
- [x] 环境变量：`config.py` 的 `A09_MOCK_AUTH_TOKEN` 必需、host 只允许 `127.0.0.1`/`localhost`（`::1` 不再列入）、port 校验；`.env` 在 `.gitignore` 中（本机 `.env` 可存在，按 README 复制后检查仍通过）、`.env.example` 只占位
- [x] 前端测试源码：`frontend/tests/unit/` 6 个 Vitest 测试（新增 `client.test.ts` 消费 A8 `apiFetch`、`components.test.tsx` 渲染 A8 组件；`auth.test.ts` 覆盖 `loginWithSession`/`logout`）；`frontend/src/a8/` 为 A7/A8 只读副本，检查器与 `a08/` 逐文件比对；`frontend/tests/e2e/fullstack.spec.ts` 一条 E2E（`getByRole`/`getByLabel`、无 `waitForTimeout`；检查器去掉注释与标题后核对登录/商品/提问步骤）；`package.json` 固定主版本、无 `latest`
- [x] API/集成测试：`tests/test_mock_api.py` 覆盖契约/鉴权/登录登出/错误信封（含上传 422 `request_id` 与响应头一致）/CORS 预检/上传/集成流程；`main.py demo-flow` 命令行走查
- [x] 可访问性清单：`ACCESSIBILITY_CHECKLIST.md`（键盘/焦点/标签/播报/对比度/缩放；axe 只作地图）
- [x] 代码评审清单：`CODE_REVIEW_CHECKLIST.md` 10 项，用本章代码作样例
- [x] SSE vs WebSocket：只做取舍表，不实现 WebSocket；检查脚本扫描无 WebSocket 实现
- [x] 离线检查：`check_integration.py` / `main.py check`（文本/结构为主 + CORS/上传小段行为检查，另含独立项“无 WebSocket 实现”，不是 Vitest/Playwright/axe）；pytest 正反例（含反向契约漂移、`Vary` 行为、上传大小/类型行为、E2E 步骤删除、`.env` 复制后通过、A8 副本漂移）
- [x] 层级一致：读法/层级/验收均写 L3 = 选做 4 或挑战 1–3 之一；选做 3 为 L2，不列入 L3
- [x] `cors.py` 先判通配符再判 http(s) 来源：`["*"]` 得到“不能使用 * 或通配符/允许凭据时不能包含通配符”的明确错误；`demo-cors` 对不允许来源/方法明确打印“拒绝（403）且无 Allow-Origin（`preflight_headers` 返回 None）”
- [x] 上传用例说明与测试一致：`upload_cases.json` 为用例元数据，`test_mock_api.py` 覆盖合法/错误类型/超限/空文件/缺字段/带路径文件名，`demo-flow` 覆盖合法 PNG 与 text/plain 两条
- [x] 必做 5 的 `demo-flow` 前写明 PowerShell 配置占位令牌（`Copy-Item .env.example .env` 或 `$env:A09_MOCK_AUTH_TOKEN = "local-demo-mock-token"`）；必做 2 的反向漂移给出 `pytest -k new_route` / `-k new_model` 命令；必做 6 指向独立项“无 WebSocket 实现”
- [x] 只读边界：不改 A5/A6/A7/A8；不改主 `book/_quarto.yml`、`_quarto-publish.yml`、`index.qmd`、`published.txt`

## 未运行 / 待验证（不得写成已完成）

- [ ] `python main.py check` / `demo-cors` / `demo-flow` / `pytest` / `ruff` / `format` / `compileall` / `quarto render`：**未运行**（本机未执行；命令与用途见 `RUNS.md` 第 2 节）
- [ ] Vitest、Playwright、浏览器、`npm install`、`tsc`：**未运行**（本机未装前端依赖/浏览器；不是 L1/L2 验收前提）
- [ ] 真实 A5+A6 联调走查、真实 CORS 浏览器预检、axe 扫描：未运行（axe 只有地图）
- [ ] CI/CD、浏览器兼容矩阵、部署、HTTPS/反向代理：L3 地图，未验证（归 A13）
- [ ] 对象存储与生产上传：归 A17，未实现
- [ ] macOS/Linux、远端 CI、干净环境重装依赖：未验证
