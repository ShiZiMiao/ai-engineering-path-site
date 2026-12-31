# A5 FastAPI 后端

本目录是 A5 的教学代码：把 A4 在本机进程里跑的护栏/工具授权/审批思路，服务化成前端和其他系统可调用的 HTTP 接口，离线演示 **路由与 Pydantic 校验、OpenAPI 契约、统一错误信封、Session/JWT 认证、RBAC 与多租户隔离、限流、Request ID 与结构化日志、async 与 SSE、内存任务队列/重试/幂等、Webhook 签名**。

> **教学服务，不是平台真实 API。** 不联网、不调用真实模型/外部 API/数据库/云服务、不需要 Docker；CPU-only。
> 只读复用 8 件教学商品（SP001–SP008）与 4 条退换货规则；不新增数据事实/ID/schema/seed/gold。
> 合成账号（`buyer_demo`/`agent_demo`/`ops_demo`/`other_tenant_demo`）、合成租户（`tenant_a`/`tenant_b`）与构造请求夹具由 `config.json`/测试运行期构造，**不是真实用户或平台数据**。
> `POST /api/v1/consultations` 是教学桩回复，不是模型输出；A4 护栏/工具授权只在 `service.py` 留接入点注释，不复制实现。
> 会话、限流、幂等记录与任务队列全部在进程内内存：**单进程、重启丢失、多实例不共享**；生产持久化/外部队列/分布式限流只给地图（L3，未验证）。
> 认证签名密钥与 Webhook 签名密钥**只从环境变量读取**（`SHIGUANG_AUTH_SECRET`、`SHIGUANG_WEBHOOK_SECRET`），缺失时 `create_app` 启动失败；`.env` 不入库，仓库只留 `.env.example` 占位。
> **安装依赖需联网一次，装好后运行时离线、无 API key。** 运行时依赖 FastAPI、Uvicorn、Pydantic v2、httpx、PyJWT；pytest、ruff 只用于工程门。

## 文件

```text
a05/
├── app.py             # create_app()：路由、依赖、异常处理器、中间件；docs_url=None、redoc_url=None
├── config.py          # config.json + 只走环境变量的签名密钥；缺密钥 create_app 启动失败
├── schemas.py         # Pydantic v2 请求/响应/错误/任务/回调模型（extra="forbid"）
├── facts.py           # 只读事实：8 件商品、4 条规则（不新增数据事实）
├── auth.py            # PBKDF2 校验、Session 存取、HS256 JWT 签发/校验、当前主体依赖
├── rbac.py            # 角色→权限矩阵、require_permission
├── errors.py          # AppError 与统一错误信封异常处理器
├── rate_limit.py      # 内存固定窗口限流（按租户/主体/路由）、429 + Retry-After
├── middleware.py      # Request ID、JSON 结构化日志、延迟计时、未捕获异常转 500 信封
├── service.py         # 教学桩 handler；A4 护栏/工具授权接入点注释
├── async_demo.py      # async 并发 vs 阻塞事件循环的演示 helper
├── jobs.py            # 内存任务存储/队列/状态机/重试退避/幂等键/SSE 事件流
├── webhook.py         # HMAC-SHA256 签名/验签、MockTransport 投递与重试、接收端去重
├── main.py            # demo-routes / demo-auth / demo-authz / demo-errors / demo-observability /
│                      # demo-async / demo-jobs / demo-webhook / openapi / serve
├── config.json        # 合成账号 PBKDF2 哈希、角色权限、限流配额、任务/回调演示配置
├── tests/             # pytest + TestClient 契约/认证/授权/租户/错误/限流/日志/async/SSE/任务/Webhook
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml / .env.example / .gitignore
```

## 安装与运行（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/track-a/a05
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

安装依赖需联网一次，装好后运行时离线、无 API key。运行时依赖已固定为起草时本机实际可导入版本（`fastapi==0.141.1`、`starlette==1.6.0`、`uvicorn==0.52.4`、`pydantic==2.11.7`、`httpx==0.28.1`、`PyJWT==2.12.1`）；升级前请查官方文档。

先准备环境变量（`.env.example` 只有本地占位值，不要提交 `.env`）：

```powershell
Copy-Item .env.example .env
# create_app 启动时会把 .env 的 KEY=VALUE 补进环境变量（不覆盖已设置的终端变量）
# 也可以不用 .env，直接在终端设置：
$env:SHIGUANG_AUTH_SECRET = "local-demo-auth-secret"
$env:SHIGUANG_WEBHOOK_SECRET = "local-demo-webhook-secret"
$env:SHIGUANG_DEMO_PASSWORD = "password"
```

> `config.json` 里的每个演示账号只存 `salt` 与 `password_hash`（PBKDF2-HMAC-SHA256，4096 次，32 字节，`salt="salt"`）。仓库内哈希对应公开的 PBKDF2 测试向量口令 `password`（本地教学占位，**不是真实账号或真实密码**），`.env.example` 里 `SHIGUANG_DEMO_PASSWORD=password` 与它一致，复制即可复跑；想换口令可本地生成新哈希：`python -c "from auth import hash_password; print(hash_password('你的本地占位口令', 'salt', 4096))"`，替换 `config.json` 里的 `password_hash`，并把 `SHIGUANG_DEMO_PASSWORD` 设为同一值。

### 命令契约（输出结构见各节；实跑记录见 `RUNS.md`，第 1、2 轮修改后的复核待调度方实跑）

```powershell
python main.py demo-routes        # 路由、Pydantic 校验、404/422、8 个 item_ids、facts 规则计数、OpenAPI 路径、/docs 关闭
python main.py demo-auth          # 无凭证/错密码 401、JWT 登录、篡改 token、Session 登录/登出/过期、缺 SHIGUANG_AUTH_SECRET 启动失败
python main.py demo-authz         # viewer/support/admin 权限、403、跨租户 404、请求体 tenant_id 422、header 租户提示被忽略
python main.py demo-errors        # 422/400/401/403/404/202/409/500/429 与 Retry-After、限流主体隔离与窗口恢复
python main.py demo-observability # X-Request-ID 透传/生成/非法替换、JSON 日志字段、敏感串检查
python main.py demo-async         # async 并发 vs 阻塞事件循环、SSE 事件流与未认证 401
python main.py demo-jobs          # 202、同 key 同体重放、异体 409、跨租户 404、重试成功/永久失败
python main.py demo-webhook       # HMAC 签名、验签、重放去重、篡改失败、时间戳过期、非回环 callback_url 422、投递重试
python main.py openapi            # 打印路径、每路由 request/response 模型名、securitySchemes、各 schema 字段（完整错误响应体用 serve 看 /openapi.json）
python main.py serve --port 8769  # 只绑定 127.0.0.1（避开基础册第 59–62 章的 8765–8768）；只提供接口，不处理任务队列
```

> `serve` 不启动 worker：经 `serve` 创建的 `POST /api/v1/escalations` 任务会一直停在 `queued`、`attempts=0`，SSE 只推 `queued` 再 `[DONE]`。任务只由 `demo-jobs`、`demo-webhook` 或测试里的 `process_available()` 驱动；要观察任务完成请运行 `demo-jobs`。

### 契约与错误信封

- `/api/v1` 路由：`GET /items`、`GET /items/{item_id}`、`POST /consultations`、`POST /auth/token`、`POST /auth/session`、`POST /auth/logout`、`GET /me`、`POST /escalations`（202）、`GET /jobs/{job_id}`、`GET /jobs/{job_id}/events`（SSE）；教学演示 `POST /api/v1/lab/error`（非平台端点）。
- 请求模型 `extra="forbid"`：请求体出现 `tenant_id` 等未允许字段返回 422；`tenant_id` 只从认证主体取，header/query 的租户提示一律忽略、不参与归属判断也不作日志字段。
- 统一错误信封：`{"error": {"code": "...", "message": "...", "request_id": "...", "details": [...]?}}`；`request_id` 同时回写响应头 `X-Request-ID`。
- 错误码表：`validation_error`(422)、`bad_request`(400)、`unauthenticated`/`invalid_token`/`invalid_credentials`(401)、`forbidden`(403)、`not_found`(404)、`idempotency_conflict`(409)、`rate_limited`(429 + `Retry-After`)、`internal_error`(500)。
- `/openapi.json` 保留；**`/docs`、`/redoc` 默认关闭**（`docs_url=None`、`redoc_url=None`）。离线看 `/openapi.json` 或 `python main.py openapi`（打印每路由 request/response 模型名与各 schema 字段；完整错误响应体用 `serve` 后看 `/openapi.json`），不新增本地静态托管。

### 认证、授权与多租户

- 本地教学实现：Session（服务端随机 id + `HttpOnly`/`SameSite=Lax` Cookie，内存存储）与 JWT（HS256、短 TTL、固定算法、校验 `exp`）；PBKDF2 校验密码。不是生产级认证系统。
- `/api/v1/auth/token` 是本地 OAuth2 密码模式风格的 token 端点，**密码模式仅教学演示、不是生产推荐**；生产主流是授权码 + PKCE。OIDC/真实 IdP/RS256/JWKS/刷新轮换/内省撤销只放 L3 地图并标“未验证”。
- RBAC：`viewer`（读商品/咨询/me）、`support`（+ 创建转人工任务/读任务）、`admin`（+ `lab:error`）；角色权限在 `config.json` 的 `roles`，缺权限返回 403。
- 多租户：8 件商品是共享只读事实，不按租户切分；租户边界只落运行时资源（会话、任务、回调、日志上下文）；跨租户访问任务统一返回 404；请求体带 `tenant_id` 返回 422。

### 限流、Request ID 与日志

- 内存固定窗口限流，按 `tenant_id:username:route` 计数，配额在 `config.json` 的 `rate_limits`；超限返回 429 + `Retry-After`。单进程、重启清零、多实例不共享。
- `X-Request-ID` 合法（8–64 位 `[A-Za-z0-9._-]`）则透传，否则生成新的；响应头回写（含错误与 500）。
- 结构化日志（`a05.access`，JSON）字段：`event`、`request_id`、`user_id`、`tenant_id`、`role`、`method`、`route`（路由模板）、`status`、`latency_ms`、`error_code`；不记 Authorization、Cookie、token、密码、请求体原文或原始 PII。

### async、SSE、任务与 Webhook

- `demo-async` 用 `asyncio.gather` 对比 `await asyncio.sleep` 与在 `async def` 里调用 `time.sleep`；`GET /api/v1/jobs/{job_id}/events` 用 async generator 返回 `text/event-stream`，每个 `data:` 行是 `{job_id,request_id,seq,status,attempts,wait_ms?,error_code?}`，结束发 `data: [DONE]`（应用层约定，不是 SSE 规范）。
- `POST /api/v1/escalations` 返回 `202` + `{job_id,status,location,replayed}` 与 `Location` 头；必须带 `Idempotency-Key`（8–64 位）。同主体/租户/路由 + 同 key + 同请求体 → 同一 job（`replayed=true`）；同 key 异体 → 409。任务状态机 `queued → running → retrying → succeeded | failed`；重试针对临时错误，上限 `job_max_attempts`，退避 `job_backoff_seconds * 2^(attempt-1)`；永久错误直接 `failed`。任务只由 `demo-jobs`、`demo-webhook` 或测试调用 `process_available()` 驱动，不启动后台线程；`serve` 不处理任务队列。
- `callback_url` 仅允许本地回环 `http://` 或 `https://` 的 `127.0.0.1:<port>/...` / `localhost:<port>/...`（且端口必填）；Webhook 用 HMAC-SHA256 对 `timestamp + "." + body` 签名，请求头 `X-A05-Timestamp`、`X-A05-Signature: sha256=...`、`X-A05-Event-Id`；接收端验签、检查时间窗口、按 `event_id` 去重。投递失败按 `webhook_max_attempts` 重试，投递状态单独记在 `webhook_status`，不把通知失败记成任务失败。测试用 `httpx.MockTransport`，不访问外部网络；生产 HTTPS/SSRF 防护/托管投递只放 L3 地图（未验证）。任务创建与每次尝试写 `a05.job` 结构化日志（`job.created`：`event/job_id/attempt=0/request_id/tenant_id/status/wait_ms=null`；`job.attempt`：`event/job_id/attempt/request_id/status/wait_ms`），任务记录与 SSE 事件带 `request_id`。
- `consultations` 是教学桩：`SP001–SP008` 只读，返回“教学桩回复，不是模型输出，不新增平台规则”；`service.py` 注释标出 A4 输入/输出护栏与工具授权的接入点。

### 工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

测试全部离线：`TestClient` 进程内；Webhook 用 `MockTransport`；时钟用 `Clock(start=...)` 注入，退避 sleep 用注入函数，不依赖外部端口。`test_async_pair_vs_blocking_logs` 与 `test_sse_pending_job_times_out_gracefully` 保留毫秒级真实等待（约 50ms / 20ms），用于验证事件循环阻塞与超时行为；其余测试不真实等待。

### 工程状态

- 2026-12-24 调度方实跑初稿：`pytest` 24 passed，`ruff`/`format`/`compileall` 通过（记录见 `RUNS.md`）。
- 第 1、2 轮修改后的 `demo-*`、`pytest`、`ruff`、`format`、`compileall`、`quarto render` **待调度方实跑复核**。

## 已知边界与未验证

- 内存会话/限流/幂等/任务：单进程、重启丢失、多实例不共享；不接真实数据库/Redis/消息队列/云服务。
- 真实 OAuth2/OIDC/RS256/JWKS/刷新轮换/内省撤销、分布式限流/API 网关、外部队列/死信、托管 Webhook、真实数据库持久化：只给 L3 地图与接口草图，未验证。
- `serve` 真实 Uvicorn 启动、远端 CI、macOS/Linux、干净环境重装依赖：待调度方实跑。
- 本目录代码为教学示例，不构成生产级认证/授权/安全方案。
