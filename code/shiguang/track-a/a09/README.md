# A9 全栈联调

本目录是 A9 的教学代码：在 A5 后端与 A6–A8 前端之上，离线演示 **API 契约与环境变量、CORS 与预检、Session Cookie / Bearer JWT 鉴权与存储取舍、multipart 文件上传契约与本地 mock、SSE vs WebSocket 取舍、Vitest + 一条 Playwright E2E 源码、API/集成测试、可访问性与代码评审清单**；配一个 **Python 标准库离线检查脚本** `check_integration.py` 与可离线运行的本地 mock API。

> **教学 mock，不是 A5，也不是平台真实 API。** 运行时与离线检查只用 Python 3.12 标准库；**不安装 Node/前端依赖、不安装浏览器、不联网**、不调用真实模型/外部 API/数据库/云服务、不需要 Docker；CPU-only。
> **不改 A5/A6/A7/A8**：只读对照 A5 `schemas.py`/`app.py`/`errors.py`/`facts.py`、A6 `index.html`/`serve.py`、A7 类型、A8 组件与 fixtures；8 件教学商品 `SP001–SP008`（`SP007` 面议 `price_yuan` 为 `null`）只读复用；`SP999` 是构造的不存在编号；不新增数据事实/ID/schema/seed/gold。
> **文件上传只写契约、前端校验与本地 mock**：`POST /api/v1/mock/uploads` 是本章教学 mock 端点（不是 A5 端点、不是平台接口，不在 A5 契约清单里），**只解析与计数，不写磁盘、不保存文件**（`stored: false`）；不接收也不存储真实文件；对象存储、签名 URL、生产上传归 A17《产品化：发布助手》。
> **CORS 只在 a09 自己的本地 mock 与静态配置里演示**：`fixtures/cors_config.json` 是显式来源白名单（不含 `*`），`cors.py` 做预检/实际响应头；不改 A5，不向 A5 添加 `CORSMiddleware`。
> **前端测试只给可检查源码**：`frontend/tests/unit/` 6 个 Vitest 测试（含消费 A8 `apiFetch` 与组件的 `client.test.ts`、`components.test.tsx`）与 `frontend/tests/e2e/fullstack.spec.ts` 一条 Playwright E2E 是**源码**；本机未安装 Node 前端依赖与浏览器、**未运行**；`python main.py check` 以文本/结构级检查为主（另对 CORS 与上传做小段行为检查），**不是 TypeScript 编译器、不是 Vitest/Playwright 运行器、不是 axe 扫描、不启动浏览器**。
> **安装工程门依赖（pytest/ruff）需联网一次，装好后运行时离线、无 API key。**

## 文件

```text
a09/
├── config.py            # 环境变量：A09_MOCK_AUTH_TOKEN 必需、host 只回环、port；.env 补空缺不覆盖；加载/校验 cors 配置
├── cors.py              # CORS 纯函数：来源白名单、预检头、实际响应头、Vary: Origin；拒绝 * + 凭据
├── upload.py            # 教学上传校验与 multipart 最小解析：字段/类型/1 MiB/文件名；只计数不落盘
├── mock_server.py       # 本地 mock API（127.0.0.1:8771）：items/me/consultations/upload mock/auth/登录/登出/OPTIONS
├── main.py              # CLI：check / demo-cors / demo-flow / serve-mock
├── check_integration.py # Python 标准库离线检查（文本/结构 + CORS/上传行为；不是 Vitest/Playwright/axe）
├── tests/
│   ├── test_a09.py      # pytest：检查脚本正反例（契约双向漂移、CORS *、Vary 行为、上传大小/类型行为、本地存储、.env、密钥、WebSocket、E2E 步骤、清单）
│   └── test_mock_api.py # pytest：mock 服务的契约/鉴权/登录登出/错误信封/CORS 预检/上传/集成流程
├── frontend/
│   ├── package.json     # 可选工具链声明（固定主版本，不写 latest；不安装）
│   ├── tsconfig.json    # 沿用 A7/A8 strict 口径 + jsx: react-jsx（供自愿装 tsc 时使用）
│   ├── vitest.config.ts / playwright.config.ts  # 配置源码（未运行）
│   ├── src/
│   │   ├── env.ts       # parseApiBase：只读 VITE_API_BASE（公开配置，不能放密钥）
│   │   ├── auth.ts      # 内存 token、Authorization: Bearer、credentialsMode、401 两种提示、loginWithSession/logout（消费 A7 类型）
│   │   ├── upload.ts    # validateUpload：类型白名单/1 MiB/文件名/空文件；FormData
│   │   ├── contract.ts  # A5 端点/错误码/模型常量；MOCK_ENDPOINTS.uploads
│   │   └── a8/          # A7 四个类型文件与 A8 的 view-state/endpoints/guards/client/三个组件的只读副本（检查脚本与 a08/ 比对一致）
│   └── tests/
│       ├── unit/env.test.ts / auth.test.ts / upload.test.ts / contract.test.ts / client.test.ts / components.test.tsx  # Vitest 源码（未运行）
│       └── e2e/fullstack.spec.ts  # 一条 Playwright E2E 源码（未运行）
├── fixtures/
│   ├── api-contract.json   # A5 契约只读抄录（端点/模型/错误码/错误信封；mock 端点仅列 mock_only_endpoints）
│   ├── cors_config.json    # 静态 CORS 配置：显式来源列表、方法/头/凭据/max_age/expose（无 *）
│   ├── items.json          # 8 件商品构造夹具（SP007 price_yuan null）
│   └── upload_cases.json   # 上传用例元数据（合法/错误类型/超限/空文件/缺字段/带路径文件名）
├── ACCESSIBILITY_CHECKLIST.md  # 可访问性手工/静态检查清单（键盘/焦点/标签/播报/对比度/缩放；axe 地图）
├── CODE_REVIEW_CHECKLIST.md    # 代码评审清单 10 项（契约/鉴权/凭据/CORS/环境/上传/测试/可访问性/边界/AI 复核）
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml / .env.example / .gitignore
```

## 安装与运行（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/track-a/a09
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

工程门与离线检查：

```powershell
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py check` 是一项项打印 `[PASS]`/`[FAIL]`，最后打印 `check 汇总：<通过数>/<总数> 通过` 与一行说明：`A9 check_integration：以离线文本/结构检查为主，另对 CORS 响应头与上传 handle_upload 做小段行为检查；不是 TypeScript 编译器、不是 Vitest/Playwright 测试运行器、不是 axe 扫描、不启动浏览器；前端测试是否运行见 RUNS.md。`

### 环境变量（本地占位，不是真实密钥）

`.env` 在 `.gitignore` 中、不入库，仓库只留 `.env.example` 占位；本机可按下面方式复制 `.env` 跑 mock（复制后 `python main.py check` 仍应通过）。`config.py` 启动时读取：

| 变量 | 必需 | 说明 |
|---|---|---|
| `A09_MOCK_AUTH_TOKEN` | 是 | 本地占位令牌（如 `.env.example` 的 `local-demo-mock-token`）；缺失/空白时 `ConfigError` 并拒绝启动 |
| `A09_MOCK_HOST` | 否 | 只允许 IPv4 回环 `127.0.0.1` / `localhost`（`ThreadingHTTPServer` 默认 IPv4，不提供 `::1`），默认 `127.0.0.1` |
| `A09_MOCK_PORT` | 否 | 1–65535，默认 `8771` |

本机 `.env` 只补空缺、不覆盖终端已有环境变量。可直接 `Copy-Item .env.example .env`，或在终端设置 `$env:A09_MOCK_AUTH_TOKEN = "local-demo-mock-token"`。

### 命令契约（输出结构见各节；实跑记录见 `RUNS.md`）

```powershell
python main.py check                 # 离线检查：契约对照/CORS/环境/鉴权存储/上传/前端源码结构/清单
python main.py demo-cors             # 允许来源预检、拒绝来源、拒绝方法、* + 凭据被拒、实际响应头（构造示例）
python main.py demo-flow             # 临时启动 mock：401 → Bearer me/items/SP001/SP999 → 教学桩 → 上传成功/拒绝 → 错 token → Cookie → 登录/登出
python main.py serve-mock --port 8771  # 只绑回环，供手工 curl/浏览器走查；不落盘、不联网
```

> `check_integration.py` 以文本/结构级检查为主（CORS 与上传另做小段行为检查）：查文件、契约与 A5 双向只读对照、CORS 配置与响应头行为、鉴权/存储口径（含登录/登出）、上传校验与不落盘（含 `handle_upload` 行为）、环境变量、Vitest/Playwright 源码结构与 A8 只读副本比对、可访问性/评审清单、无 WebSocket 实现、无密钥；**不运行 TS 测试、不执行组件、不渲染浏览器、不等于 Vitest/Playwright/axe 通过**。

### mock 端点（教学，不是 A5）

- **A5 同形**：`GET /healthz`、`GET /api/v1/me`、`GET /api/v1/items`、`GET /api/v1/items/{item_id}`、`POST /api/v1/consultations`（教学桩回复 `stub: true`，不是模型输出）；Bearer 或 Cookie `a05_session=mock-session-constructed`；统一错误信封与 `X-Request-ID`；`OPTIONS` 预检。
- **教学 mock 登录/登出**：`POST /api/v1/auth/session` 只认合成账号 `buyer_demo` 与本地占位口令 `password`，返回 `SessionResponse` 并下发 `HttpOnly; SameSite=Lax` 的 `a05_session` Cookie；错误口令 401 `invalid_credentials`；`POST /api/v1/auth/logout` 需凭证，返回 `{"ok": true}` 并清 Cookie。这不是真实认证。
- **教学 mock**：`POST /api/v1/mock/uploads`，`multipart/form-data`，字段 `file`（必填、单个）与 `purpose`（可选）；接受 `image/png`、`image/jpeg`、`image/webp`，单文件 ≤ 1 MiB；成功 201 `{"ok": true, "filename", "content_type", "size_bytes", "stored": false}`；失败 422 `validation_error`（`details` 为 `loc`/`msg`/`type`）；**不写磁盘**。
- **鉴权失败**：无凭证 401 `unauthenticated`、错误 Bearer/Cookie 401 `invalid_token`、`Authorization` 不是 Bearer 401 `unauthenticated`。

## 可选真实前端工具链（不安装、需联网、不是验收前提）

本机未安装 Node 前端依赖，`npm install` / `npx vitest run` / `npx playwright test` / `npx tsc --noEmit` **均未运行**。愿意联网尝试的读者可以：

```powershell
cd code/shiguang/track-a/a09/frontend
npm install
npx tsc --noEmit
npx vitest run
# Playwright E2E：还需安装浏览器，并先启动 A5（8769）与 A6（8770）
npx playwright install chromium
npx playwright test
```

- `package.json` 固定主版本（不写 `"latest"`），不提交 `node_modules/`、`package-lock.json`、`test-results/`、`playwright-report/`（已 `.gitignore`）。
- Playwright 被测对象是 **A6 同源代理页面 + A5 后端**：先按 A5 README 启动 `python main.py serve --port 8769`，再按 A6 README 启动 `python main.py serve --port 8770`；A5 的合成账号口令见 A5 README（本地占位 `password`，不是真实账号）。
- 若实跑，把命令、Node/npm/依赖版本、退出码与输出记入 `RUNS.md`；有差异以实际为准。**仍是可选，不作验收前提。**

## 工具与官方入口（写作时主流做法，请查最新官方文档；只作地图，不安装、不绑版本）

- Vitest：<https://vitest.dev/guide/>；Testing Library：<https://testing-library.com/docs/>；jsdom：<https://github.com/jsdom/jsdom>
- Playwright：<https://playwright.dev/docs/intro>、定位器：<https://playwright.dev/docs/locators>
- 可访问性：WCAG 概览 <https://www.w3.org/WAI/standards-guidelines/wcag/>；axe：<https://www.deque.com/axe/>
- CORS / Cookie：MDN <https://developer.mozilla.org/zh-CN/docs/Web/HTTP/CORS>、<https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Cookies>
- Mock Service Worker：<https://mswjs.io/>；GitHub Actions（L3 地图，归 A13）：<https://docs.github.com/actions>

## 离线检查查什么

`check_integration.py` 逐项检查（以文本/结构级为主，另对 CORS 与上传做行为验证；不解析完整 TS、不执行 JS、不运行 TS 测试）：

1. 文件齐全（`config.py`、`cors.py`、`upload.py`、`mock_server.py`、`main.py`、`frontend/`（含 `src/a8/` 只读副本与 6 个单测）、`fixtures/`、清单与文档、`tests/` 等）；
2. **A5 契约只读对照（双向）**：用 `ast` 读取 A5 `schemas.py` 的模型字段、正则提取 `app.py` 的路由，与 `fixtures/api-contract.json` 双向比对——既查 A5 少了/改了契约里的模型与路由，也查 A5 多了契约未登记的模型或路由；错误码必须是 A5 源码里的错误码子集；契约不能出现未登记路由（`/api/v1/mock/uploads` 只允许出现在 `mock_only_endpoints`）；A5 不应出现 mock 上传端点；
3. CORS：`allow_origins` 非空、无 `*`、`allow_credentials` 与 `*` 不同用；`allow_methods` 含 GET/POST/OPTIONS；`allow_headers` 含 Content-Type/Authorization；`expose_headers` 含 `X-Request-ID`/`Retry-After`；**行为检查**：实际调用 `cors.py` 的 `preflight_headers`/`actual_headers`，检查允许来源回显 + `Vary: Origin` + `Allow-Credentials` + `Max-Age`，拒绝来源无 `Allow-Origin` 但带 `Vary`，`*`+凭据和单独 `*` 都被 `validate_cors_config` 以明确错误拒绝；
4. 环境变量：`.gitignore` 忽略 `.env`（本机 `.env` 允许存在：按 README 复制 `.env.example` 后检查仍应通过）；`.env.example` 只含占位；`config.py` 有 `A09_MOCK_AUTH_TOKEN`/`ConfigError`/`ALLOWED_HOSTS`/`load_env_file`；`frontend/src/env.ts` 只读 `VITE_API_BASE`；前端源码无 `VITE_*SECRET|TOKEN|PASSWORD|KEY`、无真实密钥样式串；
5. 鉴权与存储：`auth.ts` 有 `Authorization`/`Bearer`/`same-origin`/`include`、401 两种提示、`loginWithSession`/`logout`（消费 A7 `validateLoginForm`、`SessionResponse`）；前端源码无 `localStorage`/`sessionStorage`、无 `token=` 等 URL 形式；`mock_server.py` 有 Bearer/Cookie 鉴权、401 错误码、Cookie 名 `a05_session` 与 `/api/v1/auth/session`、`/api/v1/auth/logout`；
6. 上传：`upload.py` 有类型白名单/1 MiB/`stored: False` 且不写磁盘（`upload.py` 与 `mock_server.py` 均无写盘调用）；**行为检查**：实际调用 `handle_upload`，合法 PNG 201 且 `stored=false`、超 1 MiB 422、`text/plain` 422、空文件 422、422 信封 `request_id` 等于传入的 request_id；`mock_server.py` 有 `POST /api/v1/mock/uploads`；`upload_cases.json` 有合法/错误类型/超限/空文件/缺字段用例；`frontend/src/upload.ts` 有类型/1 MiB/`FormData`/`validateUpload`，不手设 `Content-Type`；
7. Vitest/Playwright 源码结构：`vitest.config.ts` 有 `jsdom`/`tests/unit`；`playwright.config.ts` 有 `tests/e2e`/`http://127.0.0.1:8770`；`fullstack.spec.ts` 无 `waitForTimeout`；去掉注释与 `test()` 标题后，登录/商品/提问步骤仍在（`getByLabel("合成账号")`、`加载商品`、`getByLabel("问题")`、`提交问题`、`教学桩回复`）；6 个单元测试有 `describe`/`expect`、`vi.fn`、`loginWithSession`/`logout`、`apiFetch`/`isItemOutArray`、`render`/`ItemList`/`StatusBadge`/`ErrorBanner`/`getByRole`；`frontend/src/a8/` 只读副本与 `a08/` 逐文件一致；`package.json` 有 `scripts`/`devDependencies`、无 `"latest"`、有 `vitest`/`@playwright/test`/`typescript`/`@testing-library/react`/`react`/`react-dom`；不提交 `node_modules/`、`package-lock.json`、`test-results/`、`playwright-report/`；
8. 无 WebSocket 实现：独立检查项（源码中不出现 `WebSocket(`/`websockets`），不藏在别的检查里；
9. 清单与边界：`ACCESSIBILITY_CHECKLIST.md` 有键盘/焦点/标签/对比度/axe；`CODE_REVIEW_CHECKLIST.md` 有契约/鉴权/凭据/CORS/环境/上传/测试/可访问性/review-record；`RUNS.md` 写“未运行”。

> `check_integration.py` 不查类型兼容与真实浏览器表现；以文本/结构级检查为主，另对 CORS 响应头函数（`preflight_headers`/`actual_headers`）与上传 `handle_upload` 做小段行为检查；它不能当作 Vitest/Playwright/axe 通过。

## 与 A5/A6/A7/A8 的关系

- **A5**：只读对照 `schemas.py`/`app.py`/`errors.py`/`facts.py` 的路径、字段、错误信封、`Retry-After`、Session Cookie、JWT、SSE 与 8 件商品；不改 A5、不新增 A5 端点、不向 A5 加 CORS。
- **A6**：同源代理（8770→8769）、Cookie 转发、401 两种提示、EventSource 与 `close()`；本章只回链，不重讲，E2E 源码以 A6 页面为被测定点（未运行）。
- **A7/A8**：字段类型、`ApiResult<T>`、`ApiError`、`ITEM_ID_PATTERN`、`useJobEvents` 的 `close()`、文本级检查边界；只读复用/回链，不改。
- **A17**：对象存储与生产上传只点名；本章不做签名 URL、分片、病毒扫描、EXIF 清理。
- **A13**：Docker/Linux、反向代理、HTTPS、真实 CI/CD、浏览器兼容矩阵只给 L3 地图并标未验证。
- **A10《成本与延迟》**：下一章；模型路由、缓存、语义缓存与成本核算，本章不展开。
