# evaluation 公共源运行记录

> 2026-12-23 调度方本机实跑（Windows，`.venv` Python 3.12，CPU-only，离线；标准库）。fixtures 均为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> **本轮状态**：新增 `test_mrr_is_not_truncated_by_k` 并修改文档后，下列“20 passed”为上一轮实跑记录；当前测试共 21 条，**待调度方复跑后更新**，复跑前指标工程门仍按待验证处理。

## 实跑结果（在 `code/shiguang/common/evaluation/`）

| 命令 | 实际结果 |
|---|---|
| `python main.py metrics --task classification` | 退出码 0；输出 `n`、`confusion`、`metrics`（accuracy/precision/recall/f1/roc_auc）、`subgroups`；G2 切片以 `reason: 样本数 4 < min_support 5` 输出 `skip` |
| `python main.py metrics --task regression` | 退出码 0；输出 `mae/rmse/r2/mape` 与单位说明 |
| `python main.py metrics --task ranking` | 退出码 0；输出 `k/queries/recall_at_k/mrr/ndcg_at_k`（夹具读数含 `mrr=1.0`、`ndcg_at_k=0.7579237460681981`） |
| `python main.py metrics --task preference` | 退出码 0；输出含 tie 与非 tie 两种胜率口径（`v2_win_rate_non_tie=0.5`） |
| `python main.py agreement` | 退出码 0；输出 `raw_agreement`、`p_e`、`kappa`、`disagreements`、`contingency`、`status=ok` |
| `python main.py interval` | 退出码 0；输出 Wilson 区间与配对差值 bootstrap 区间（`bootstrap_seed=20261223`、`bootstrap_iters=2000`） |
| `python main.py calibration` | 退出码 0；输出分箱、`empty_bins=[]`、`ece=0.096875`、`brier=0.21560625`；空箱会 skip（测试覆盖） |
| `python main.py gate` | 退出码 0；`degraded=[]`、`skipped=[]` |
| `python main.py gate --candidate fixtures/fixture_candidate_degraded.json` | 退出码 1；`status=fail`，`degraded` 含退化项（f1） |
| `python main.py judge` | 退出码 0；stub 一致率/kappa 与 `order_flip_count=0`、`order_flip_rate=0.0`；stub 是确定性测试替身，不是真实 LLM |
| `python -m pytest -q` | 上一轮 20 passed（退出码 0）；本轮新增测试后共 21 条，待调度方复跑更新 |
| `python -m ruff check .` | `All checks passed!` |
| `python -m ruff format --check .` | `12 files already formatted`（调度方 format 1 个文件后） |
| `python -m compileall -q .` | 退出码 0 |

## 组装与字数

- 第二轮审稿修订后（共享 `body.qmd` 同步到 A12/B2/C2，A 册接入）：`--check` 结果 `ok: 12 shared chapter(s) up to date`（调度方实测）。
- `book/common/evaluation/body.qmd` 正文 6,262 字；终稿生成章：A12 `book/track-a/12-evaluation-system.qmd` 8,295、B2 `book/track-b/02-evaluation-system.qmd` 8,290、C2 `book/track-c/02-evaluation-system.qmd` 8,291（均 ≤8,300；以调度方实测为准）。
- `book/common/modules.json` 已登记 `evaluation`：A12 pending false（已生成）、B2/C2 pending false。
- 本轮按审稿意见修改了共享 `body.qmd`（段落类比、IR 口径、五类检查类比、kappa 措辞、契约字段、L3 未验证说明、ruff format 命令等），并同步 B2/C2 共享段；A12 生成章共享段与 `body.qmd` 一致。
- `fixtures/` 全部标注“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；ID 泛化前缀 `FX`/`QX`/`FXR`。

## 未验证

- macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检。
- 真实 LLM-as-judge、外部评测集、真实 API/GPU（L3 地图范围，未实现/未验证）。
- 缺契约/缺阈值/缺 bootstrap_seed 报错退出 2 的路径由测试覆盖，未在真实缺文件环境逐一触发。
