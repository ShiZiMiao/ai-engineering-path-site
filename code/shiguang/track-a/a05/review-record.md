# A5 review record

> 状态：第 3 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-a`（见 `RUNS.md`）。

> 状态：第 2 轮修改完成，静态核对；2026-12-24 调度方已对初稿实跑（`pytest` 24 passed、`ruff`/`format`/`compileall`、`preflight` 8025 字，见 `RUNS.md`）；第 1、2 轮修改后的命令、测试、渲染与字数**待调度方实跑复核**。

## 意图

- 方向 A 第 5 章（A5）在 A4 的安全护栏之后，把本机进程内的能力服务化成可被前端和其他系统调用的 HTTP 后端：
  路由与 Pydantic 校验、OpenAPI 契约、统一错误信封、Session/JWT 认证、RBAC 与多租户隔离、限流、
  Request ID 与结构化日志、async 最小必要知识与 SSE、内存任务队列/重试/幂等、Webhook HMAC 签名。
- 三簇：C-A5-1 接口契约与服务边界、C-A5-2 身份认证/授权/多租户隔离、C-A5-3 异步执行与任务可靠性。
- L1/L2 离线可复跑（TestClient + MockTransport + 注入时钟）；L3 只给 OAuth2/OIDC/外部队列/限流/Webhook 托管地图与接口草图，标未验证。
- 裁决落实：合成账号/租户/任务/夹具不进案例圣经；只读 8 件商品与 4 条规则；请求体 `tenant_id` 422、header/query 忽略；
  `/docs`、`/redoc` 关闭；签名密钥只走环境变量（或由本地 `.env` 补进）、缺密钥启动失败；`config.json` 只放 PBKDF2 哈希；a05 不跨目录 import A4。

## 改动

- 新增 `book/track-a/05-fastapi-backend.qmd`（8 编号节 + 1 unnumbered 章末块）。
- 新增 `code/shiguang/track-a/a05/`：`app.py`、`config.py`、`schemas.py`、`facts.py`、`auth.py`、`rbac.py`、
  `errors.py`、`rate_limit.py`、`middleware.py`、`service.py`、`async_demo.py`、`jobs.py`、`webhook.py`、
  `main.py`、`config.json`、`tests/conftest.py`、`tests/test_a05.py`、README/DATA_CARD/RUNS/CHECKLIST/review-record、
  `requirements.txt`、`pyproject.toml`、`.env.example`、`.gitignore`。
- 新增 `book/track-a/assets/images/a05/`：`fig-a5-1-request-pipeline-{light,dark}.svg`、
  `fig-a5-2-async-job-pipeline-{light,dark}.svg`；正文另含 Mermaid 图 `fig-a5-authz`。
- 更新 `GLOSSARY.md`：补 A5 术语与术语边界（含 HMAC/PBKDF2/PKCE/JWKS/RS256/SSRF/CSRF/MFA/TTL）。
- 更新 `.github/workflows/track-a.yml`：加入 `a05` 依赖安装与 lint/format/compile/test 循环；更新 `book/track-a/_quarto.yml` 加入 05 供本地预览。
- 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`code/shiguang/track-a/published.txt`、其他章与案例圣经。

## 我跑了什么

- 初稿实跑（调度方，2026-12-24）：`python -m pytest -q` → 24 passed；`ruff check .` / `ruff format --check .` → 通过（16 个 `.py` 文件）；`python -m compileall -q .` → 退出码 0；`preflight --volume 方向A --chapter 5` → 8025 字；`demo-routes`、`demo-auth` 已跑（见 `RUNS.md`）。
- 第 1、2 轮修改后本会话未执行命令；`demo-*`、`pytest`（预期 28 个）、`ruff`、`format`、`compileall`、`quarto render` **待调度方实跑复核**。
- 静态核对：章节结构、概念预算三簇与类比、术语定义、数据只读复用、`tenant_id` 处理、`/docs` 关闭、密钥与 `.env` 加载、任务日志/`request_id`/SSE 断开清理、限流配置启动校验、`callback_url` http/https 回环口径、不出现 `WO`、不跨目录 import A4、不改主书/发布配置。
- 依赖版本核对：初稿按本机可见版本固定 `fastapi==0.141.1`、`starlette==1.6.0`、`uvicorn==0.52.4`、`httpx==0.28.1`、`PyJWT==2.12.1`、`pydantic==2.11.7`（pytest/ruff 沿用 A4 版本）。

## 我查了什么

- 概念预算：3 簇（C-A5-1/2/3），§1 不计；术语首次给英文+定义+类比；区分认证/授权/工具授权；区分基础册第 59/62/17 章已讲层次。
- 数据口径：只读 `SP001–SP008` 与 4 条退换货规则；合成账号/租户/任务/请求夹具运行期构造，标构造示例/测试夹具（教学桩）；不新增数据事实/ID/schema/seed/gold；不改案例圣经；全章无 `WO`。
- 安全口径：请求体 `tenant_id` 走 `extra="forbid"` → 422；header/query 租户提示忽略且不进日志权威字段；跨租户 404；`/docs`、`/redoc` 关闭；签名密钥只走环境变量（或本地 `.env` 补进，不入库）；`.env.example` 仅占位；token/密钥/密码/Cookie 不进日志/响应/URL。
- 教学口径：consultation 端点标教学桩；`service.py` 只写 A4 接入点注释；不复制护栏逻辑；OAuth2/OIDC/RS256/JWKS/外部队列/限流托管只标未验证。

## 发现（第 2 轮修改）

- worker/serve 边界：原正文只写“worker 由命令/测试驱动”，读者按 README 启动 `serve` 后任务一直 queued。已明确：只有 `demo-jobs`、`demo-webhook` 与测试驱动 `process_available()`，`serve` 只提供接口、不处理队列；`cmd_serve` 启动提示同步说明，正文 §7 与 README 同步。
- 缺密钥输出：`demo-auth` 原同时移除 `SHIGUANG_AUTH_SECRET` 与 `SHIGUANG_WEBHOOK_SECRET`，输出两个缺失变量；改为只移除 `SHIGUANG_AUTH_SECRET`，正文示例保持单变量 `缺少环境变量：SHIGUANG_AUTH_SECRET`，与脚本一致。
- HS256 术语：§3 JWT 首次出现处补“即 HMAC-SHA256（基于 HMAC 与 SHA-256 的共享密钥签名算法）+ 类比”。
- `openapi` 输出：`main.py openapi` 改为打印每路由的 request/response 模型名与各 schema 字段名；正文 §2、必做 1 与 README 同步“完整错误响应体用 `serve` 后看 `/openapi.json`”。
- `job.created` 日志字段：`jobs.py` 的 `job.created` 补 `attempt=0`、`wait_ms=null`，使正文“`event/job_id/attempt/request_id/status/wait_ms`”对两类事件都成立；README 同步。
- `demo-routes` 输出：打印 `item_ids=['SP001', ..., 'SP008']`，必做 1 可按该行核对 8 件商品；正文 §2 输出示例与 README 同步。

## 发现（第 1 轮修改）

- 任务日志与关联：正文原先写“任务日志与事件带 job_id，并能回链到 source request_id”，但代码没有日志与 `request_id` 字段。已实现：`JobStore`/`JobManager` 保存 `request_id`，`app.py` 传入 `request.state.request_id`，`jobs.py` 写 `a05.job` 日志（`job.created`、`job.attempt`：`job_id/attempt/request_id/status/wait_ms`），SSE 事件带 `request_id`，并补测试。
- `.env` 文档与代码不一致：已加 `load_env_file()`（启动时把 `.env` 补进环境变量，不覆盖终端变量）；`.env.example`/README/正文改为“`.env` 或终端 `$env:`”；缺密钥测试用临时 `ENV_PATH`。
- 预期输出错误：§7 重试示例改为 `attempts=2`、5 个事件；Webhook 示例补 `时间戳过期` 与 `投递重试`，并在 `demo-webhook` 里先刷新 token 再测非回环 `callback_url`（避免被 401 掩盖）。
- 必做与命令不一致：`demo-auth` 补登出/重新登录；`demo-errors` 补限流主体隔离、窗口内 429、时钟推进 61s 恢复；`demo-webhook` 补投递重试；`demo-routes` 打印 rules 计数；必做 2 改为 3 种 L1 错误码；必做 1 说明规则只作内部只读事实、不提供规则接口。
- 限流配置校验：`config.py` 启动时校验 `rate_limits` 为正整数，非法 `create_app` 抛 `ConfigError`，有测试。
- SSE 节选：正文节选改为与 `jobs.py` 一致的 `TERMINAL_STATUSES`/内联 chunk/`try/finally` 统计；补客户端取消清理测试。
- 端点清单：补 `/healthz` 与 `/api/v1/lab/error`（`lab:error` 不再悬空）。
- `callback_url`：正文/README 与 `schemas.py` 统一为回环 http/https。
- 术语与类比：补 HMAC/PBKDF2/PKCE/JWKS/RS256/SSRF/CSRF/MFA/TTL 与三簇类比，`GLOSSARY.md` 同步；§2 路由表述与实现一致。
- 记录：`RUNS.md` 修正文件数为 16；README/CHECKLIST/review-record 区分“初稿已实跑”与“第 1 轮修改后待复核”。

## 已知未验证 / 待回填

- 第 1、2 轮修改后的 `demo-*`、`pytest`（预期 28 个）、`ruff`、`format`、`compileall`、`quarto render book/track-a`：待调度方实跑复核。
- 字数：待调度方用 `scripts/count_cjk.py` 复核（目标 8,000、硬上限 8,300）；初稿 8025，第 2 轮修改后静态估算正文约 8,280。
- `serve` 真实 Uvicorn 启动与回环 Webhook 投递、浏览器双主题/Mermaid/SSE 目检：待实跑。
- macOS/Linux、远端 CI、干净环境重装依赖：未验证。
- L3：真实 OAuth2/OIDC/IdP/RS256/JWKS/刷新轮换/内省撤销、外部队列/Redis/DB/分布式限流/托管 Webhook、OpenTelemetry/Trace：不安装、不运行，只概念地图与接口草图（未验证）。
