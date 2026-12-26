# A13 运行记录

> 2026-12-25 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。

## 终稿实跑结果（在 `code/shiguang/track-a/a13/`；共享逻辑在 `code/shiguang/common/docker-linux/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 25 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 11 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 13` | 通过（8295 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/13-docker-linux-deploy.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 均 `ok: 14 shared chapter(s) up to date` |

## 修复记录

`migration_map.py` 的 A2 路径取成 `BASE.parents[1] / "a02"`（指向 `track-a` 之外），导致 1 个测试 `FileNotFoundError`；改为 `BASE.parent / "a02"` 后 25 passed + 4 skipped。

## 未验证 / 未单独复跑

- 本章 README 列出的 `deploy_pipeline.py` 各门禁分支、`loopback_drill.py` 的 loopback/port-busy/fallback 子命令、公共 `main.py storage --plan`：本回合仅跑 `pytest`（覆盖主路径与迁移映射），未逐条单独复跑，不写成已运行。
- 真实 Docker/nginx/PostgreSQL/pgvector/VPS/HTTPS（L3 地图）、macOS/Linux、远端 CI、浏览器渲染与 Mermaid 目检、干净环境重装。
