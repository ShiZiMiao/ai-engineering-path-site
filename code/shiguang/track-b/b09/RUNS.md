# B9 运行记录

> 2026-12-25 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；numpy，CPU-only，离线；无 GPU/API/Docker/云）。合成实验夹具/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b09/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 15 passed、5 skipped（练习 TODO 默认 skipped） |
| `python main.py check` | 退出码 0（含 `no_its_or_ipw_in_main: true` 等边界检查） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 16 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 9` | 通过（8294 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/09-ab-experiment-causal.html` 生成） |

修复记录：初稿 `data.py:255` 两语句粘同一行导致 `SyntaxError` 与收集失败，拆行；`ruff --fix` 修 2 处；压缩正文冗余到 8294 字。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/09-ab-experiment-causal.qmd`：终稿正文 **8294** 字（≤8300）。
- 未验证：真实实验平台/线上流量/因果库、业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装。
- 合成夹具读数不是业务因果结论；不进入案例圣经。
