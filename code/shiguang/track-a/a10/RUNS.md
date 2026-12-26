# A10 运行记录

> 2026-12-25 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，纯标准库 + pytest/ruff；无 GPU/API/Docker/云）。构造示例/合成夹具，不是报价或实测。

## 终稿实跑结果（在 `code/shiguang/track-a/a10/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 52 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 15 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 10` | 通过（8278 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/10-cost-latency.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |

修复记录：第 1 轮阻塞后改稿并用 `ruff --fix` 清理 `main.py` 未使用 import（`ledger.latency_summary`），52 passed。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/10-cost-latency.qmd`：终稿正文 **8278** 字（≤8300）。（任务书经裁决定名《成本与延迟》，不是多模态应用。）
- 未验证：真实模型单价/供应商账单/线上延迟与成本实测（L3 地图与合成参数示例）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
