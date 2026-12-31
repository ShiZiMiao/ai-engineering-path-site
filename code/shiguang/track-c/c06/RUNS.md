# C6 运行记录

> 2026-12-24 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；纯标准库，CPU-only，离线；无 GPU/API/Docker/云）。夹具/示例参数为测试夹具/示例参数，不是法律要求/不是合规结论/不是真实组织读数。

## 终稿实跑结果（在 `code/shiguang/track-c/c06/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 8 passed、4 skipped（练习默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 9 files already formatted / 退出码 0 |
| 仓库根 `build_track_common.py --check` | `ok: 8 shared chapter(s) up to date` |
| 仓库根 `check_track_common.py` | 通过 |
| 仓库根 `preflight --volume 方向C --chapter 6` | 通过（生成章 8291 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/06-compliance-risk.html` 生成） |

## 组装与字数

- 公共源 `book/common/compliance-risk/body.qmd` 6267 字（≤6300）；`wrapper-c.qmd` 2024 字；C6 生成章 `book/track-c/06-compliance-risk.qmd` **8291** 字（≤8300）。
- `book/common/modules.json` 已登记 `compliance-risk`（A16/B14 pending true，C6 pending false）；`build --check` 通过（8 shared chapters）。
- 公共源 `compliance-risk` 初稿 `pytest` 49 passed；调度方修 `risk` 空清单被误报缺字段的问题后全绿（`risk_assess.py` 先判空清单返回 skip）。

## 未验证

- 真实法务意见、监管备案/报告、内容审核服务、治理审计/认证（L3 地图，未验证可跳过）；本章不提供法律意见或合规定论；示例参数不是法律要求或合规结论。
- macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
