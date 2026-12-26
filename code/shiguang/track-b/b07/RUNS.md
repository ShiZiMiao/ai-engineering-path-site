# B7 运行记录

> 2026-12-24 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；numpy，CPU-only，离线；无 GPU/API/Docker/云）。合成曝光-点击-转化日志/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b07/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 23 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 15 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 7` | 通过（8292 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/07-advertising-algorithm.html` 生成） |

## 字数与未验证

- `scripts/count_cjk.py book/track-b/07-advertising-algorithm.qmd`：终稿正文 **8292** 字（≤8300）；终稿按《广告算法》（封面/标题经主编裁决修正，不是 CV）。
- 未验证：真实广告投放/实时竞价组件、校准与归因工具、业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装。
- 合成夹具读数不是广告效果结论；不进入案例圣经。
