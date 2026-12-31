# B5 运行记录

> 2026-12-24 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；numpy）。合成数据/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b05/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 15 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 5` | 通过（8294 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/05-recommender-advanced.html` 生成） |

## 字数与未验证

- `scripts/count_cjk.py book/track-b/05-recommender-advanced.qmd`：终稿正文 **8294** 字（≤8300）。
- 未验证：真实深度推荐模型/ANN 引擎/业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
- 读数为合成教学数据，不构成业务效果承诺。
