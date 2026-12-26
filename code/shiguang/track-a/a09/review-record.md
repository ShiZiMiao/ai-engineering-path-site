# A9 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“未运行”；离线文本检查不等于真实测试通过。

## 1. 人工核对项（静态）

| 项 | 核对内容 | 结果 |
|---|---|---|
| 契约只读对照 | `fixtures/api-contract.json` 的模型字段与 A5 `schemas.py` 一致；端点与 `app.py` 一致；**双向**检查：A5 新增未登记路由/模型也失败；错误码是 A5 子集；mock 上传只在 `mock_only_endpoints` | 未运行（`python main.py check` 未在本机执行） |
| CORS | `fixtures/cors_config.json` 无 `*`；`allow_credentials` 与 `*` 不同用；`cors.py` 回显 `Origin` + `Vary: Origin`；检查器**实际调用** `preflight_headers`/`actual_headers` 验行为；`mock_server.py` 拒绝来源 403 且无 ACAO | 未运行（`demo-cors` 与 pytest 未在本机执行） |
| 鉴权与存储 | 内存 token；无 `localStorage`/`sessionStorage`；无 token 进 URL；401 两种提示文案与 A6/A8 一致；`loginWithSession`/`logout` 消费 A7 的 `validateLoginForm`/`SessionResponse`/`ApiResult<T>`；mock 有 `/api/v1/auth/session`、`/api/v1/auth/logout` | 未运行（离线检查未在本机执行） |
| 上传 | 类型白名单/1 MiB/空文件/文件名校验；mock 不写磁盘、`stored: false`；上传 422 信封 `request_id` 等于本次请求 `X-Request-ID`；检查器**实际调用** `handle_upload` 验行为；前端 `FormData` 不手设 `Content-Type` | 未运行（pytest 未在本机执行） |
| 环境变量 | `.env` 在 `.gitignore` 中（本机 `.env` 可存在，按 README 复制后检查仍通过）；`.env.example` 只占位；缺 `A09_MOCK_AUTH_TOKEN` 报 `ConfigError`；host 只允许 `127.0.0.1`/`localhost`（不再列 `::1`） | 未运行（pytest 未在本机执行） |
| 前端测试源码 | 6 个 Vitest 测试（含 `client.test.ts` 消费 A8 `apiFetch<T>`、`components.test.tsx` 渲染 A8 组件、`auth.test.ts` 覆盖登录/登出）与 1 条 Playwright E2E 为可检查源码；`frontend/src/a8/` 只读副本与 `a08/` 比对一致；定位器用 `getByRole`/`getByLabel`；无 `waitForTimeout` | 源码已核对，**未运行** |
| 清单 | `ACCESSIBILITY_CHECKLIST.md` 与 `CODE_REVIEW_CHECKLIST.md` 可执行、含结论表 | 已核对 |
| 边界 | 不改 A5/A6/A7/A8；不实现 WebSocket；不新增数据事实；无真实密钥/PII | 已核对 |
| 代码评审清单结果 | 用 `CODE_REVIEW_CHECKLIST.md` 自评 10 项 | 待主编审核时逐项确认（见下） |

## 2. 代码评审自评（对照 `CODE_REVIEW_CHECKLIST.md`）

| # | 项 | 结果 | 备注 |
|---|---|---|---|
| 1 | 契约 | 通过（静态） | 契约与 A5 只读对照，检查脚本覆盖 |
| 2 | 认证与授权 | 通过（静态） | 受保护端点均校验 Bearer/Cookie；CORS 不代替鉴权 |
| 3 | 凭据与存储 | 通过（静态） | 内存 token、无本地存储/URL token |
| 4 | 跨源 | 通过（静态） | 显式来源、`Vary: Origin`、拒绝 `*`+凭据 |
| 5 | 环境与密钥 | 通过（静态） | `.env` 忽略、`.env.example` 占位 |
| 6 | 上传 | 通过（静态） | 校验、不落盘、生产边界归 A17 |
| 7 | 测试与证据 | 部分 | 离线 pytest 未运行；Vitest/Playwright **未运行** |
| 8 | 可访问性 | 待人工 | 清单已给；手工走查未做（无浏览器） |
| 9 | 边界与文档 | 通过 | 未改其他目录/数据事实 |
| 10 | AI 代码复核 | 本文件 | 未运行项与残余风险已列 |

## 3. 未运行 / 已知限制

- `main.py check`、`demo-cors`、`demo-flow`、pytest、ruff、format、compileall、quarto render：**未运行**（本机未执行；命令与用途见 `RUNS.md` 第 2 节）。
- Vitest、Playwright、浏览器、`npm install`、`tsc`：**未运行**。
- 真实 A5+A6 联调走查、真实 CORS 浏览器预检、axe 扫描：**未运行**（axe 只有地图）。
- mock 是教学实现：不持久化、不模拟限流/多租户；只认一个合成账号 `buyer_demo` 与本地占位口令，不模拟真实认证；不代表 A5 或生产行为。
- 对象存储、生产上传、CI/CD、部署、HTTPS/反向代理：归 A17/A13，本章只点名。
- 本目录代码为教学示例，不构成生产级安全/认证/跨源方案。
