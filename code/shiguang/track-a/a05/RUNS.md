# A5 运行记录

> 2026-12-24 调度方本机实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；FastAPI 0.141.1 / Starlette 1.6.0 / pydantic 2.11.7 / httpx / PyJWT，离线 TestClient；无真实外部 API/DB/云/Docker）。合成账号、租户与构造场景；本地演示口令只从环境变量 `SHIGUANG_DEMO_PASSWORD` 读取，仓库不写真实密钥。

## 终稿实跑结果（在 `code/shiguang/track-a/a05/`）

| 命令 | 结果 |
|---|---|
| `python main.py demo-routes` | 退出码 0；`POST /api/v1/consultations` 带 `tenant_id` → 422 `validation_error`；正常 → 200 教学桩回复；`/openapi.json` 列出 11 条路径；`/docs`、`/redoc` 404 |
| `SHIGUANG_AUTH_SECRET=… SHIGUANG_WEBHOOK_SECRET=… SHIGUANG_DEMO_PASSWORD=… python main.py demo-auth` | 演示账号登录签发 HS256 token 与会话（离线合成账号） |
| `python -m pytest -q` | **28 passed**（含改稿新增的 4 条测试） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 21 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 5` | 通过（8280 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/05-fastapi-backend.html` 生成） |

修复记录：

- 安装 `requirements.txt`（fastapi/uvicorn/pydantic/httpx/PyJWT）后 `ruff check --fix` 修 1 处 import 排序、`ruff format` 整理 6 文件。
- 测试辅助 `make_client(config)` 把配置字典误当作 `app` 传入（3 个失败：限流 500、SSE 超时、任务重试）；改为 `make_client(make_app(config))` / `make_client(make_app(config, sleep_fn=…))` 后初稿 24 passed、终稿 28 passed。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/05-fastapi-backend.qmd`：终稿正文 **8280** 字（≤8300）；第 3 轮双审双方通过。
- 未验证：真实 OAuth2/OIDC/JWT 身份提供方、Redis/消息队列/数据库/多实例会话与限流、HTTPS/反向代理、Docker/云部署、真实 webhook 接收方（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
