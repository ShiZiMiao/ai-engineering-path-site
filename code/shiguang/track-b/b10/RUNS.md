# B10 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；numpy，CPU-only，离线；无 GPU/API/Docker/云）。合成指标/实验夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b10/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 25 passed、5 skipped（练习 TODO 默认 skipped） |
| `python main.py check` | 退出码 0 |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 17 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 10` | 通过（8245 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/10-business-metrics-experiment.html` 生成） |

修复记录：初稿 ruff 3 处 import 顺序问题，`ruff check --fix` 修复；`ruff format` 整理；压缩正文冗余到 8245 字。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/10-business-metrics-experiment.qmd`：终稿正文 **8245** 字（≤8300）。
- 未验证：真实指标平台/实验平台/BI 工具、业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装。
- 合成夹具读数不是业务结论；不进入案例圣经。
