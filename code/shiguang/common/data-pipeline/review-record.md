# review record（公共源 data-pipeline）

- 日期：2026-12-23
- 范围：`code/shiguang/common/data-pipeline/`（`main.py`、`pipeline.py`、`checks.py`、`kappa.py`、`fixtures/`、`tests/`、`README.md`）与 `book/common/data-pipeline/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；泛化 ID `FX*`；不使用 `SP/U/BI/LE` 前缀；不写入 `summary.json`；不进入 `docs/case-shiguang.md`；不作为验收 gold
- AI 生成说明：代码与夹具由 AI 代理起草，按人工审阅记录逐项复核；未验证项如实列在下方

## 复核项

| 项 | 状态 | 说明 |
|---|---|---|
| 清洗→去重→切分的顺序固定 | 调度方复核 | `pipeline.run_pipeline` 固定顺序；先精确去重后近重复，最后切分；`main.py clean-dedup-split` 实跑台账见 `RUNS.md` |
| 契约无默认 seed/切分 | 调度方复核 | 缺 `split.seed`/`split.by`/`split.ratios` 抛 `ValueError`，CLI 退出 2；pytest 覆盖 |
| 三类数据测试与 skip 语义 | 调度方复核 | 角色/阈值为 null 输出 `skip` 与原因；`ok` 只表示无 `fail`；`main.py check/tests` 实跑 pass |
| 泄漏检查覆盖 | 调度方复核 | 跨 split 精确重复、近重复、分组重叠、时间顺序、禁止特征五类；`check` 实跑 pass |
| kappa 公式与退化情形 | 调度方复核 | `p_e≈1` 时 `kappa=None` 并写 skip 说明；`main.py kappa` 实跑 `raw_agreement=0.9, kappa=0.6153846153846153` |
| CLI 退出码 | 调度方复核 | 0 通过 / 1 fail / 2 参数或输入错误；`main.py clean-dedup-split/check/kappa/tests` 实跑退出码 0 |
| 测试夹具标注 | 调度方复核 | 文件名、文件头、README、正文首次出现处四处标注；ID 前缀 `FX` |
| 工程门 | 调度方实跑 | `pytest` 16 passed；`ruff check` 通过（修 E741）；`ruff format --check` 8 files；`compileall` 退出码 0；详见 `RUNS.md` |

## 未验证项

- macOS/Linux 实机运行：未验证（本机 Windows，命令按 README 运行）。
- CI 配置：本目录尚无 workflow，未验证。
- 大规模近重复：全量 Jaccard 仅适用于夹具规模，LSH/MinHash 未实现（L3 地图范围）。
- `quarto render book/track-b|track-c` / 生成章与 `build_track_common.py --check`：待 B1/C1 wrapper 定稿后运行。
