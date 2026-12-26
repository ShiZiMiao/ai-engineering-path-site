# A14 运行记录

> 2026-12-25 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a14/`；共享逻辑在 `code/shiguang/common/inference-deploy/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 17 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 14` | 通过（8133 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/14-inference-optimization.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；B12 8248、C4 8260 |

## 未验证

真实 GPU、vLLM/SGLang/llama.cpp、量化与线上吞吐延迟实测（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
