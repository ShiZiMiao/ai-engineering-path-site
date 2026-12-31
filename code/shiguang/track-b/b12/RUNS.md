# B12 运行记录

> 2026-12-25 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b12/`；共享逻辑在 `code/shiguang/common/inference-deploy/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、8 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 12` | 通过（8252 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/12-inference-optimization.html` 生成） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；C4 8264 字 |

## 修复记录

写作会话改了 `inference-deploy` 公共 body 的字段说明（合理补全，保留）；字数均在 8300 以内。

## 未验证

真实 GPU、vLLM/TensorRT-LLM、量化与线上吞吐延迟实测（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
