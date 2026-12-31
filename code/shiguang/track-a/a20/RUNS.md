# A20 运行记录

> 2026-12-27 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a20/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 14 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 17 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 20` | 通过（8265 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/20-resume-project-story.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 本回合说明

- 看门狗自动跑完 draft → 第 1–3 轮审稿 → close；本回合未手改正文。
- 看门狗找不到 A21 的原因：A20 章末只写「下一章《面试：本方向八股与业务场景》」，没有 `A21` 前缀；A21 由调度方手动建 state。

## 未验证

真实投递、ATS、面试流程（L3 地图）；就业与薪资承诺不在本书范围；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
