# B14 运行记录

> 2026-12-26 调度方最终实跑（第 11 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b14/`；共享逻辑在 `code/shiguang/common/compliance-risk/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 7 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 14` | 通过（8298 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/14-compliance-risk.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；C6 8239 |

## 字数与主编裁决

- 全文保留 L3 六类、官方入口、`边界`、自检 8 题、选做 1–3、挑战 1–2、类比括注与章末尾段。
- 按主编裁决（`pipeline/rounds/book/b14-cap.md`）：维持 8300 硬上限；删各节末尾重复的「能……本节即达标。」收尾句（7 处），并压缩 L3 验收一句，最终 B14 8298、C6 8237。

## 未验证 / 未单独复跑

- 本回合仅跑 `pytest`（覆盖主路径）、`ruff`、`format`、`compileall`、`preflight` 与 render；README 中的 `release_compliance.py --mode run/defects/release/release --keep-release` 各分支本回合未逐条单独复跑，未写成已通过。
- 真实法务意见、监管备案、内容审核服务、外部律师（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
