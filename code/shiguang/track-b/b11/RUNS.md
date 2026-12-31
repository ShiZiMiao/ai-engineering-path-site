# B11 运行记录

> 2026-12-25 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b11/`；共享逻辑在 `code/shiguang/common/docker-linux/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 20 passed、4 skipped（练习 TODO 默认 skipped） |
| `python main.py check`（共享包） | 退出码 0（见 `common/docker-linux` 测试） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 9 files already formatted / 退出码 0 |
| 公共共享包 `code/shiguang/common/docker-linux` | `pytest` 28 passed、`ruff` 通过 |
| 仓库根 `preflight --volume 方向B --chapter 11` | 通过（8298 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/11-docker-linux-deploy.html` 生成） |

## 修复记录

第 1 轮通过后 polish 导致正文 8811 字；还原被误改的 `docker-linux` 公共 body 并压缩 wrapper-b（删除重复 L3 链接段、精简自检与参考思路）到 8298 字。

## 未验证

真实 Docker 构建/推送、真实服务器、TLS 证书、PostgreSQL/pgvector 生产存储（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
