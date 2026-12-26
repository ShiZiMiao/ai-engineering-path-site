# A12 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经。

## 终稿实跑结果（在 `code/shiguang/track-a/a12/`；共享逻辑在 `code/shiguang/common/evaluation/`）

| 命令 | 结果 |
|---|---|
| `python protocol_check.py --protocol fixtures/constructed_protocol_complete.json` | 退出码 0（字段齐全，无缺失/禁用词） |
| `python protocol_check.py --protocol fixtures/constructed_protocol_missing.json` | 退出码 1（报告缺失字段） |
| `python protocol_check.py --protocol fixtures/no_such_file.json` | 退出码 2（文件不存在） |
| `python -m pytest -q` | 12 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 10 files already formatted / 退出码 0 |
| 公共 `code/shiguang/common/evaluation` | `pytest` 21 passed、`ruff check` 通过、`ruff format --check` 通过 |
| 仓库根 `preflight --volume 方向A --chapter 12` | 通过（8295 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/12-evaluation-system.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 均 `ok: 12 shared chapter(s) up to date` |

## 字数（调度方 `count_cjk.py` 实跑读数）

- A12 生成章 **8295**；公共 `evaluation` body **6268**、wrapper-a **2027**。
- B2 **8296**、C2 **8297**（均 ≤8300）。

## 本轮共享源改动说明

保留写作会话对公共 `evaluation` body 的合理修正（kappa 公式、Recall/MRR/NDCG 标准 IR 口径、契约字段说明）；删减 wrapper 末尾链接段、3 处类比填充、自检第 6 条与选做/挑战部分冗余项，把三册压回 8300 以内。

## 未验证

真实 LLM-as-judge、外部 benchmark、线上 A/B 与灰度（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
