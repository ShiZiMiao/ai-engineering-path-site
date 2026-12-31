# A5 完成自检清单

> 状态：第 2 轮修改完成，静态核对；2026-12-24 调度方已对初稿实跑（`pytest` 24 passed、`ruff`/`format`/`compileall`、`preflight` 8025 字，见 `RUNS.md`）；**第 1、2 轮修改后的 `demo-*`、`pytest`、`ruff`、`format`、`compileall`、`quarto render` 待调度方实跑复核**。未验证项如实保留，不写“已通过”。

| 门 | 检查 | 状态 |
|---|---|---|
| G1 结构 | H1 `# FastAPI 后端`（不写章号）；8 编号节 + 1 unnumbered 章末块；前置 A1–A4 与基础册第 59–62 章；跨章引用用 A1/A4/A5 与“基础册第 N 章”；章末留 A6 问题；2 组 SVG 浅/深成对 + 1 张 Mermaid（`fig-a5-authz`） | 通过（静态核对）；`book/track-a/_quarto.yml` 已加入 05 供本地预览；未改 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt` |
| G2 代码 | `demo-routes/demo-auth/demo-authz/demo-errors/demo-observability/demo-async/demo-jobs/demo-webhook/openapi`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` | 初稿实跑通过（24 passed）；**第 1、2 轮修改后待调度方实跑复核** |
| G3 事实 | 只读复用 8 件商品 `SP001–SP008` 与 4 条规则；不新增数据事实/ID/schema/seed/gold；不出现 `WO`；`consultations` 标教学桩；合成账号/租户/任务/请求夹具标构造示例/测试夹具；正文预期输出与脚本行为一致（重试 `attempts=2`、Webhook 投递重试、非回环 422、限流窗口恢复、任务日志 `job.created`/`job.attempt` 字段、`item_ids`、`openapi` 输出、`serve` 不处理任务）；HS256 首次出现给出 HMAC-SHA256 解释 | 通过（静态核对） |
| G4 教学 | 3 个概念簇 C-A5-1/2/3，各自在首次定义处给出类比（办事大厅/门禁工牌楼层/餐厅点单）；§1“真实一天”不计簇；L1 = §1–§3 + 必做 1–4（必做 2 只要求 3 种 L1 可产生的错误码），L2 = §1–§8 + 必做 5–8 + 本地工程门；无“显然/易得/众所周知”；练习分必做/选做/挑战；自检先问后答 | 通过（静态核对） |
| G5 一致 | 术语首次给英文+定义+类比（HMAC/PBKDF2/PKCE/JWKS/RS256/SSRF/CSRF/MFA/TTL 与 HS256 已补），同步 `GLOSSARY.md`；认证/授权/工具授权区分；Session/JWT/OAuth2 口径含“密码模式仅教学演示、不是生产推荐”，不写“生产级认证”；`tenant_id` 只取主体，请求体 `tenant_id` 422、header/query 提示忽略；`/docs`、`/redoc` 关闭；`callback_url` http/https 回环口径正文与代码一致 | 通过（静态核对） |
| G6 工程 | 类型注解、logging（请求与任务日志）、config（启动校验 `rate_limits`、`.env` 补空缺）、pytest、README/DATA_CARD/RUNS/CHECKLIST/review-record；`.gitignore` 含 `.venv/`、`.env`、缓存；不跨目录 import A4；`config.json` 无签名密钥；`.env.example` 仅占位 | 通过（静态核对）；CI `track-a.yml` 已加入 `a05`（初稿实跑通过；第 1 轮修改后待复核） |
| G7 时效/算力 | 工具层只给地图与官方入口并标“写作时主流做法/未验证”；CPU-only；安装依赖需联网一次、装好后运行时离线；L3 只留草图/地图并标未验证 | 通过（静态核对） |
| G8 AI 审查 | review-record 按固定字段写；已实跑项与第 1 轮修改后待复核项分开写，未实跑项如实标“待调度方实跑/未验证” | 通过（静态核对） |

## 第 1、2 轮修改落实

- 任务日志真实落地：`jobs.py` 新增 `a05.job` 结构化日志（`job.created`：`event/job_id/attempt=0/request_id/tenant_id/status/wait_ms=null`；`job.attempt`：`event/job_id/attempt/request_id/status/wait_ms`），`JobStore`/`JobManager` 保存 `request_id`，`app.py` 把 `request.state.request_id` 传入 `create_escalation`；SSE 事件带 `request_id`；测试 `test_job_logs_and_stream_carry_request_id` 覆盖。
- `.env` 加载：`config.py` 新增 `load_env_file()`（不覆盖已有终端变量），`create_app` 启动时调用；`.env.example` 可直接复制使用，README/正文/`RUNS.md` 统一说明“`.env` 或终端 `$env:`”；测试 `test_env_file_fills_missing_env_without_overriding` 覆盖；缺密钥测试用临时 `ENV_PATH`，避免工作区 `.env` 干扰。
- 任务重试输出：正文 §7 示例改为 `attempts=2`、`events=['queued', 'running', 'retrying', 'running', 'succeeded']`（`DEMO_JOBS_FAIL={"fail_times": 1}`）。
- 教学与命令一致：`demo-auth` 补 Session 登出/重新登录输出，缺密钥演示只移除 `SHIGUANG_AUTH_SECRET`（输出 `缺少环境变量：SHIGUANG_AUTH_SECRET`）；`demo-errors` 补限流主体隔离、窗口内仍 429、时钟推进 61s 后恢复 202；`demo-webhook` 先重签新 token 再测非回环 `callback_url` 422（避免被 401 掩盖），并补投递失败重试（`attempts=3`、`job_status=succeeded`、`webhook_status=failed`）；`demo-routes` 打印 `facts` 规则计数与 8 个 `item_ids`；`openapi` 打印每路由 request/response 模型名与各 schema 字段。
- worker/serve 边界：正文 §7、README、`serve` 启动提示明确“只有 `demo-jobs`/`demo-webhook`/测试驱动 worker；`serve` 只提供接口，经 `serve` 创建的任务停在 `queued`、SSE 只推 `queued` 再 `[DONE]`”。
- L1 练习对齐：必做 2 改为记录 422/404/401 三种 L1 可独立产生的错误（429 归 §4/必做 5）；必做 1 指向 `demo-routes` 的 `item_ids=` 行与 `openapi`/`serve` 的 `/openapi.json`。
- 限流配置启动校验：`config.py` 新增 `validate_config()`/`_validate_rate_limits()`，`create_app` 启动时校验 `limit`/`window_seconds` 为正整数，非法抛 `ConfigError`；测试 `test_invalid_rate_limit_config_fails_at_startup` 覆盖。
- SSE 节选与代码一致：`jobs.py` 的 `event_stream` 带 `request_id`、`TERMINAL_STATUSES`、`try/finally` 的 `active_streams`/`closed_streams` 清理；正文节选同步重写。
- 端点清单补 `/healthz` 与 `/api/v1/lab/error`；`lab:error` 权限不再悬空。
- `callback_url` 口径：正文/README 改为允许回环 `http://` 或 `https://`（与 `schemas.py` 一致）；补 `https://127.0.0.1` 测试。
- 术语与类比：正文首次出现处补 HMAC/PBKDF2/PKCE/JWKS/RS256/SSRF/CSRF/MFA/TTL 的英文+定义+类比，HS256 首次出现补“即 HMAC-SHA256（共享密钥签名）”；三簇补类比；`GLOSSARY.md` 新增对应词条与边界；§2 路由表述与实现一致。
- 测试缺口：新增 `test_sse_disconnect_cleanup`（客户端取消后 `active_streams=0`、`closed_streams` 递增）、`test_job_logs_and_stream_carry_request_id`；README/正文测试矩阵说明只保留毫秒级短等待（async 对比约 50ms、SSE 超时约 20ms）。
- 记录一致性：`RUNS.md` 写实跑记录（24 passed / 16 个 `.py` 文件）并单列“第 1、2 轮修改后待复核”；README/CHECKLIST/review-record 同步。

## 已知未验证 / 待回填

- 第 1、2 轮修改后的 `demo-*`、`pytest`、`ruff`、`format`、`compileall`、`quarto render book/track-a`：待调度方实跑复核（初稿实跑见 `RUNS.md`）。
- 字数：第 1、2 轮修改有增删，`scripts/count_cjk.py book/track-a/05-fastapi-backend.qmd` 待调度方复核（目标 8,000、硬上限 8,300）；静态估算正文约 8,280。
- 真实 Uvicorn `serve`、本机回环 Webhook 投递（测试用 `MockTransport`）、浏览器双主题/Mermaid/SSE 目检：待实跑。
- macOS/Linux、远端 CI、干净环境重装依赖：未验证。
- L3：真实 OAuth2/OIDC/IdP/RS256/JWKS/刷新轮换、外部队列/Redis/DB/分布式限流/托管 Webhook、OpenTelemetry/Trace 平台：不安装、不运行（只概念地图与接口草图，未验证）。
