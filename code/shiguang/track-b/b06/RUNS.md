# B6 运行记录

> 2026-12-24 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；numpy，CPU-only，离线；无 GPU/API/Docker/云）。合成查询-文档-点击夹具/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b06/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 15 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 6` | 通过（8298 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/06-search-algorithm.html` 生成） |

修复记录：第 2/3/4 轮改稿后正文超限（8406/8661 字），调度方压缩 L3/自检/参考思路冗余与排障表行，末轮 8298 字通过。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/06-search-algorithm.qmd`：终稿正文 **8298** 字（≤8300）。
- 未验证：真实搜索引擎/向量检索/LTR 工具、业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装。
- 合成夹具读数不是搜索效果结论；不进入案例圣经。
