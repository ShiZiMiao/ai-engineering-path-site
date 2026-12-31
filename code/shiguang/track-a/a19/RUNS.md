# A19 运行记录

> 2026-12-27 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a19/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 20 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 19` | 通过（8262 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/19-launch-retro-portfolio.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 本回合修过的问题

- 看门狗自动开章时把中文标题 slug 剥成 `19-`，生成了 `book/track-a/19-.qmd`；已改名为 `19-launch-retro-portfolio.qmd`，同步修正 state（slug/book_path）、`_quarto.yml`、`index.qmd` 与册内文档引用；看门狗 slug 规则已修（简历/面试/其他中文标题）。
- 看门狗自动跑完 editor/apply/draft/review 3 轮/close；本回合未改动 review-record。

## 未验证 / 未单独复跑

- 本回合仅跑 `pytest`（覆盖主路径）、`ruff`、`format`、`compileall`、`preflight` 与 render；README 中 `main.py checklist/retro/claims/portfolio/summary/check` 与缺陷夹具未逐条单独复跑，未写成已通过。
- 真实上线平台、招聘/作品集托管平台（L3 地图）；就业与薪资承诺不在本书范围；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
