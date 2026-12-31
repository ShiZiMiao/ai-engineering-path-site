# B16 运行记录

> 2026-12-26 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b16/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 18 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 16` | 通过（8241 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/16-resume-project-story.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |

## 未验证 / 未单独复跑

- 本回合仅跑 `pytest`（覆盖主路径）、`ruff`、`format`、`compileall`、`preflight` 与 render；README 中的 `resume_story.py bullets/star/followups/summary` 与缺陷夹具分支未逐条单独复跑，未写成已通过。
- 真实投递、面试官/ATS 反馈与招聘平台（L3 地图）；就业与薪资承诺不在本书范围；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
