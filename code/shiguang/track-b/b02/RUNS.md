# B2 运行记录

> 2026-12-23 调度方最终复核（第 6 轮双审通过后，`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线，无 API key/GPU）。夹具/构造报告均为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。

## 实跑结果（在 `code/shiguang/track-b/b02/`）

| 命令 | 实际结果 |
|---|---|
| `python report_check.py --report fixtures/constructed_eval_report_complete.json` | 退出码 0；`status=pass`、`missing_fields=[]`、`banned_terms=[]`、`warnings=[]` |
| `python report_check.py --report fixtures/constructed_eval_report_missing.json` | 退出码 0；`missing_fields` 非空（含 `cost_latency.latency_p95_ms`），`warnings` 提示“只有一个切片或无切片对比” |
| `python -m pytest -q` | 5 passed、4 skipped（`.....ssss`；skip 为需环境/Docker 或可选的练习项） |
| `python -m ruff check .` | `All checks passed!` |
| `python -m ruff format --check .` | `10 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |
| 仓库根 `python scripts/build_track_common.py --check` | `ok: 4 shared chapter(s) up to date` |
| 仓库根 `quarto render book/track-b` | 通过（`_book/index.html` 与 `_book/02-evaluation-system.html` 生成） |

## 字数与未验证

- 终稿生成章（wrapper-b 2028 + 公共 body 6269）`scripts/count_cjk.py`：**8297** 字（≤8300）；第 6 轮双审双方通过。
- 未验证：macOS/Linux、远端 CI（本轮推送后由 `track-b` workflow 验证）、浏览器深浅图/Mermaid 目检、真实模型/API 调用与真实评测集（L3 范围）、干净环境重装依赖。
- 口径：§1 只读点名基础册第 29 章合成键盘评估样本；公共夹具与构造报告不冒充真实数据；`§6.x`/`§3.x`/`case-shiguang` 不进正文。
