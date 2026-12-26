# docker-linux 公共源运行记录

> 夹具均为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> **本轮（第 1 轮修改）状态**：已按主编意见修改 `common.py`、`release_check.py`、`config_check.py`、`mini_service.py`、`main.py`、`tests/test_docker_linux.py`、`_selfcheck.py`、`run_checks.sh`、`README.md` 与 fixture 行为文案。本会话无命令执行权限，**本轮改动后的 `pytest`、`ruff`、`compileall` 与 `main.py` 子命令结果由调度方实跑回填**，未跑项标“待调度方实跑”。

## 待调度方实跑（在 `code/shiguang/common/docker-linux/`）

| 命令 | 预期 |
|---|---|
| `python -m pytest -q` | 退出码 0；测试通过（含新增 `regression_gate_status` 缺失/skip 阻断、`ok_with_skip` 退出 1 用例） |
| `python -m ruff check .` | `All checks passed!` |
| `python -m ruff format --check .` | 文件均已格式化 |
| `python -m compileall -q .` | 退出码 0 |
| `python main.py config` | 退出码 1（skip 不算通过），`status=ok_with_skip`，`skipped=["env_values"]` |
| `python main.py config --env fixtures/fixture_env_values.env` | 退出码 0，`status=ok`，`env_values` 为 pass |
| `python main.py config --config fixtures/fixture_config_bad_secret.json` | 退出码 1，`failed` 含 `secret_scan_config`、`credential_refs` |
| `python main.py image` | 退出码 0，`status=ok`，`risks=[]` |
| `python main.py image --dockerfile fixtures/fixture_Dockerfile_bad --dockerignore fixtures/fixture_dockerignore_bad` | 退出码 1，`risks` 含至少 3 项 |
| `python main.py proxy` | 退出码 0，`status=ok` |
| `python main.py proxy --proxy fixtures/fixture_proxy_bad.json` | 退出码 1，逐项列出缺失 |
| `python main.py health` | 退出码 0，`status=ok` |
| `python main.py health --fixture fixtures/fixture_health_bad.json` | 退出码 1，`failed` 含 `process_running`、`version_match`、`latency` |
| `python main.py health --url http://127.0.0.1:<未监听端口>/health` | 退出码 1，`reachable` fail（不是 `skip`） |
| `python main.py release` | 退出码 0，`status=ok` |
| `python main.py release --release fixtures/fixture_release_bad.json` | 退出码 1，`failed` 含 `rollback`、`regression_gate_status` 等 |
| `python main.py storage` | 退出码 0，`status=ok` |
| `python main.py storage --plan fixtures/fixture_storage_plan_bad.json` | 退出码 1，`failed` 含 `connection_refs`、`migration`、`backup`、`rollback` |
| `python main.py config --config fixtures/missing.json` | 退出码 2，stderr 含 `error:` |
| `python mini_service.py --port 8080` + 另一终端 `python main.py health --url http://127.0.0.1:8080/health` | 服务启动后退出码 0；停止后探测 `reachable` fail、退出 1 |

## 未验证

- 本轮修改后的 `pytest`、`ruff`、`compileall`、`main.py` 六个子命令与 `mini_service.py` 回环探测：**待调度方实跑**，未跑项保持“未验证”。
- macOS/Linux 实机、远端 CI、真实 Docker/nginx/PostgreSQL/pgvector（L3 地图范围，未实现/未验证）。
- 浏览器渲染与 Mermaid 目检。
