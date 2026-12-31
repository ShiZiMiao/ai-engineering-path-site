# C3 运行记录

> 2026-12-24 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；无 Docker、无真实服务器、无外网/云账号）。所有夹具/构造清单为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。

## 实跑结果（在 `code/shiguang/track-c/c03/`）

| 命令 | 结果 |
|---|---|
| `python deploy_pipeline.py` | 退出码 0；`status=ok`，summary `total=6 / ok=6 / ok_with_skip=0 / fail=0 / skip=0 / error=0` |
| `python deploy_pipeline.py --checks proxy --proxy ../../common/docker-linux/fixtures/fixture_proxy_bad.json` | 退出码 1；反代配置检查 fail |
| `python deploy_pipeline.py --checks release --release ../../common/docker-linux/fixtures/fixture_release_bad.json` | 退出码 1；发布清单检查 fail |
| `python deploy_drill.py loopback` | 退出码 0；`status=pass`，本机 `127.0.0.1` 回环最小服务启动/探测/优雅停机（实际端口 3209，health `status=ok`） |
| `python deploy_drill.py port-busy` | 退出码 0；端口占用探测与排错提示通过 |
| `python deploy_drill.py fallback` | 退出码 0；夹具路径 fallback 通过 |
| `python -m pytest -q` | 13 passed、4 skipped（练习默认 skip；第 2 轮改稿后新增用例通过） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `build_track_common.py --check` / `check_track_common.py` | `ok: 5 shared chapter(s) up to date` / 通过 |
| 仓库根 `quarto render book/track-c` | 通过（`_book/index.html`、`_book/03-docker-linux-deploy.html` 生成） |

修复记录：第 1 轮改稿引入 `deploy_drill.py:121` docstring 与语句粘连的语法错误，已拆行修复；`tests/test_c03.py` 未用 `import json` 由 `ruff --fix` 清理；`ruff format` 整理。

## 组装与字数

- `book/common/docker-linux/body.qmd` 6212 字；`wrapper-c.qmd` 2075 字；生成章 `book/track-c/03-docker-linux-deploy.qmd` **8287** 字（≤8300）；第 3 轮双审双方通过。
- `book/common/modules.json` 已登记 `docker-linux`（A13/B11 pending true，C3 pending false）；`preflight --volume 方向C --chapter 3` 通过。

## 未验证

- 真实 Docker daemon、真实镜像构建/运行、真实 VPS/域名/DNS/防火墙/HTTPS/CI/CD、真实 PostgreSQL/pgvector 实例与切换（L3 地图，未验证可跳过）。
- 真实 PostgreSQL/pgvector 实机切换不在 L1/L2；本机只验证回环服务、夹具与本地降级演练，不代表真实生产上线。
- macOS/Linux、远端 CI（推送后由 `track-c` workflow 验证）、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
