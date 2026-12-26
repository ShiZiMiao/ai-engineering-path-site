# 第 28 章代码审查记录（数据与质量报告）

## 意图

为第 28 章建立可复跑的合成教学样本与数据质量报告，先锁定 9 字段、seed、缺失/异常/重复/别名设计，再写正文；本章不引入 sklearn/matplotlib。

## 改动

- 新增 `data.py`：240 行合成表，`default_rng(42)`，9 字段，`F0001`–`F0240`，18 个月时间窗，固定生成顺序。
- 新增 `quality.py`：质量报告、别名规范化、去重/冲突排除、日期解析、按日期 60/20/20 切分。
- 新增 `features.py`：训练集插补、类别/时间/文本特征、min-max 缩放。
- 新增 `pipeline.py`：随机/时间切分、`lstsq` 读数、目标泄漏/预处理泄漏诊断。
- 新增 `main.py`：`table`/`quality`/`features`/`pipeline`/`leak`/`check`。
- 新增 `practice.py` 与 `tests/`：6 个必做 TODO + 3 个 L3 TODO；`test_practice.py` 默认 skip。
- 新增 `DATA_CARD.md`、`README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增第 28 章正文 `book/foundation-upper/28-feature-engineering.qmd` 与 3 组 6 个 SVG；已加入 `book/_quarto.yml`。
- 更新 `docs/case-shiguang.md` §6.9 与变更记录；同步《全书方案》§4.2 与《内容规范》规则 5 的旧编号。

## 已运行

当前代码复跑（2026-12-11）：

- `quality`：240 行、234 个唯一 ID、4 组完全重复、2 组同 ID 冲突、51 行缺失、229 行清洗后、137/47/45 切分。
- `pipeline`：`n_features=21`、`n_train_fit=135`、`n_val_eval=46`、`train_mse=139.41`、`val_mse=756.17`。
- `pytest`：27 passed / 9 skipped；`ruff check` 与 `ruff format --check` 通过。
- `features`/`leak`/`check`：已随主编复跑跑通。

未单独记录：`table`、`compileall`、`quarto render`。当前 MSE 以 139.41/756.17 为准，不再引用旧版本读数。

## 复跑口径（按辅助编辑裁决）

执行权限由主编在写作者会话授予，或主编本地代跑；不由辅助编辑授予。复跑命令（PowerShell，从 `code/shiguang/foundation/ch28` 开始）：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py quality
```

不激活就用：

```powershell
.\.venv\Scripts\python.exe main.py quality
```

不要用裸 `python`（版本可能不是 3.12）。不能联网装依赖时，用已有 3.12 环境并记录实际 pandas/NumPy 版本。

证据落盘：把三段 stdout（原始表/清洗后/时间切分）、退出码、Python/pandas/NumPy 版本写进本记录；完整输出可存 `exports/quality_report.txt`（`exports/` 已 gitignore）。修复后重跑，不要沿用修复前的 MSE 当结论。

核对字段：`raw_rows`、`unique_listing_id`、`exact_duplicate_rows`、`conflict_ids`/`conflicting_rows`、各 `missing_*` 与 `rows_with_any_missing`、别名/异常/日期解析计数、`clean_rows`/`excluded_conflict_rows`/`excluded_missing_date_rows`、`train_rows`/`val_rows`/`test_rows`、日期边界与 `time_order_ok`。

复跑后四处对齐：`docs/case-shiguang.md` §6.9、`DATA_CARD.md`、`README.md` 的“预期输出”、正文计数与时间切分行数，统一成 stdout 实际值；时间切分写实际 train/val/test 行数与日期边界，不写“精确 60/20/20”。本轮已按 240/234/51/229/137/47/45 回填；修复后若偏离，以 stdout 为准改文档。

`quality` 退出码 0 且三段输出齐全，才算 §6.9 计数“已核对”；这只是 G2 的数据段，`features.py`/`pipeline.py`/`practice.py`/`tests/` 已落盘且 features/leak/check 已跑通，G2 整体仍等 compileall/render 验证。`clean_for_modeling` 返回的 `needs_review`/`is_anomaly` 列在特征表中显式丢弃；异常行不进 fit/eval。

## 已核对（静态）

- 9 字段与 §6.9 一致；`F0001`–`F0240`、seed=42、18 个月时间窗一致。
- 缺失设计：成色 14、使用月数 16、轴体 8、配件 10、日期 3；互不重叠，共 51 行。
- 异常设计：`listed_price` 9999/9 各 1；`usage_months` −3/240 各 1。
- 重复设计：4 组完全重复（8 行）+ 2 组同 ID 冲突（4 行）；原始 240 行、234 个唯一 ID。
- 清洗设计：去完全重复 4、排除同 ID 冲突 4、去缺失日期 3，剩 229 行。
- 未改 §6.1/§6.3/§6.4/§6.8；`listed_price`/`sold_price` 未混同 `price`/`unit_price`；`listed_at` 未写成 `created_at`。
- 未引入 sklearn/matplotlib；依赖以 `requirements.txt` 为准。
- 正文 `book/foundation-upper/28-feature-engineering.qmd` 已起草并加入 `book/_quarto.yml`；3 组 6 个 SVG 在 `book/assets/images/ch28/`。
- 正文图表编号按出现顺序为 28.1 字段、28.2 数据卡、28.3 质量问题、28.4 编码、28.5 泄漏、28.6 常见坑。
- `grep` 未发现“显然/易得/众所周知”；`git diff --check` 无空白错误（仅 LF/CRLF 警告）。
- 章节总 CJK 用 `grep` 计为 8,852；按删减量估算 body 约 8,254，仍以 `bookpipe words` 复跑为准。

## 未验证 / 风险

- 主编复跑覆盖 quality/pipeline/features/leak/check/pytest/ruff/format；`compileall`、`table` 与 `quarto render` 未单独记录。
- 本轮把 `test_fit_only_uses_train` 的 spy 扩到 `fit_imputer`/`fit_encoder`/`fit_minmax`；pytest 27 passed/9 skipped 已包含该测试。
- 时间切分 137/47/45 是复跑值；`quality.py` 的规范化键计数与空集检查已纳入 pytest。
- `pd.to_datetime` 对 `YYYY年MM月DD日` 的解析、`string` dtype 的 `<NA>` 行为已由 pytest 覆盖。
- `features.py` 的列对齐、`switch_type_unseen`、`title.str.contains`、`title_digit_count` 已由 pytest 覆盖。
- 第 28 章正文与 3 组 SVG 未做 `quarto render` 视觉检查；浅/深色加载、fig-cap/锚点需渲染确认。
- 正文未用 `pipeline/bookpipe.py words` 核字数；`grep` 总 CJK 为 8,852，估算 body 约 8,254，需复跑确认 ≤8,300。
- macOS/Linux 未验证；README 只给 PowerShell。

## 待定

- 发布配置：本章暂不加入 `book/_quarto-publish.yml`（当前只到第 27 章）；正文已加 `execute: eval: false`，render 不执行本地 data 导入；发布前再决定是否加入发布配置。
- target encoding / 特征交叉的正式落点：定稿只写“后移”，未指定章号；本章只点名，不实现、不验收；记录在此，章节通过后并入 `DEPENDENCIES.md`。
- 章节 slug 以 `pipeline/runqueue.py` 的 `28-feature-engineering` 为准；正文文件已落盘。

## 结论

数据、质量、特征、管线、练习、测试、正文与插图均已落盘。主编已复跑 quality/pipeline/features/leak/check/pytest/ruff/format：pytest 27 passed/9 skipped，正文 MSE 为 139.41/756.17，n_train_fit=135、n_val_eval=46。`compileall`、`table` 与 `quarto render` 仍未单独记录；下一步补 compileall/render，渲染检查 3 组 SVG（含 fig-cap/图号/浅深色），再用 `bookpipe words` 确认 body ≤8,300。
