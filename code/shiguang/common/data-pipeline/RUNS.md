# data-pipeline 公共源运行记录

> 2026-12-23 调度方本机实跑（Windows，`.venv` Python 3.12，CPU-only，无第三方依赖；无网络/GPU/API key）。fixtures 均为测试夹具，不是数据集。

## 已跑命令与结果（在 `code/shiguang/common/data-pipeline/`）

| 命令 | 结果 |
|---|---|
| `python main.py clean-dedup-split` | `ledger: raw=12 clean=9 dedup_exact=8 dedup_near=7 final=7; dropped clean={short_text:1,pii_marker:1,license:1}, exact_dedup=1, near_dedup=1; split={train:4,val:1,test:2}; split_by=time seed=7 near_dup_threshold=0.7`；输出目录 `runs/fixture-output`（运行产物，不入库） |
| `python main.py check` | `schema/distribution/leakage` 三类 `pass`；`rows=7`；`ok=true`；契约角色 `rec_id/time_col=ts/group_col=group_id/text_col=note_text/label_col=label/split_col=split` |
| `python main.py kappa` | `n=10`、`raw_agreement=0.9`、`p_e=0.7400000000000001`、`kappa=0.6153846153846153`（构造双标演算表，不是数据集） |
| `python main.py tests` | 自检 JSON：`check.schema/distribution/leakage` 均 `pass`；`kappa` 同上；退出码 0 |
| `pytest -q` | `16 passed` |
| `ruff check .` | `All checks passed!`（调度方修正 `tests/test_data_pipeline.py` 1 处 E741 后） |
| `ruff format --check .` | `8 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |

## 门禁与边界

- `python scripts/build_track_common.py --check` 在 B1/C1 wrapper 定稿后运行；生成章共享段来自 `book/common/data-pipeline/body.qmd`。
- body 为 6037 正文字（去代码块、去章首；目标 5,800–6,300）；含 3 个统一概念簇 C-DP-1/2/3；不含 YAML/H1/真实一天/方向名/裸章号/手写图表号。
- `fixtures/` 全部标注“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”，ID 前缀 `FX`；`runs/`、缓存与临时输出不入 Git。
- 未验证：macOS/Linux、CI、大规模近重复（仅夹具规模全量 Jaccard，LSH/MinHash 未实现）；书内 Mermaid 视觉目检待 render。
