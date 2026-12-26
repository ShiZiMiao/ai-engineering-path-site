# B1 运行记录（RUNS）

> 调度方实跑记录为上一轮（2026-12-23 早先版本）；本轮正文与依赖清单有修改（统一 pytest/ruff 版本、补 numpy/pandas），下列工程门命令**待调度方实跑**，复跑后以实际输出为准。复现清单：本目录尚未纳入版本库，代码 commit 不适用（当前为工作区版本；纳入版本库后回填真实 commit）、数据卡 `DATA_CARD.md`、seed=2032、config=`contract.json`、结果位置 `out/check.json`（不入 git）、命令见 `README.md` §4。派生视图，来源 §6.12，不改源；`fixtures/` 双标表是构造示例/测试夹具，不是数据集。

| 日期 | 命令（在 `code/shiguang/track-b/b01/`） | 结果 |
|---|---|---|
| 2026-12-23 | `python run_checks.py` | 退出码 0；写出 `out/check.json`；`schema.status=pass`（skipped 3 条：无 allowed_values/无 split/time 角色）、`distribution.status=pass`（skipped 2 条：无 min_rows_per_split/无 label_col）、`leakage.status=skip`（`split_col` 为 null）；`source="派生视图，来源 §6.12，不改源；教学运行产物"`；无业务读数、无数据行落盘 |
| 2026-12-23 | `python -m pytest -q` | `9 passed, 4 skipped`（练习默认 skip；测试覆盖 600 行、user_id 唯一、8 列、无日期列、只读加载不写数据文件、不与 §6.3 join、负例变红等） |
| 2026-12-23 | `python -m ruff check .` | `All checks passed!`（调度方修复 `view.py` 数值字符串化与 `tests/test_b01.py` E402 后） |
| 2026-12-23 | `python -m ruff format --check .` | `11 files already formatted` |
| 2026-12-23 | `python -m compileall -q .` | 退出码 0 |
| 2026-12-23 | `python ../../common/data-pipeline/main.py kappa --pairs fixtures/constructed_double_label.csv --out out/kappa.json` | `n=16`、`raw_agreement=0.9375`、`p_e=0.546875`、`kappa=0.8620689655172413`；构造示例/测试夹具，不是数据集 |
| 2026-12-23 | `python scripts/build_track_common.py` / `--check` / `check_track_common.py` | 组装 `book/track-b/01-data-pipeline-annotation.qmd`；`2 shared chapter(s) up to date`；共享段与 body 一致 |

## 调度方修复与字数

- `view.py` 的 `to_rows()` 将整数值 float 格式化为整数字符串（0 而非 0.0），让公共 `checks.check_schema` 的整数类型判定通过；不改只读视图数值、不落盘。
- `ruff check --fix` 修 import 排序与 E402；`ruff format` 调整 1 个文件。
- 组装前全章正文 8418 CJK 超硬上限；调度方压缩 wrapper 解释后，生成章正文 **8289** CJK（第 4 轮双审后终稿，≤8300，以 `scripts/count_cjk.py` 为准）；共享 body 约 6,080 字、3 簇，未压必做/验收。
- `.gitignore` 覆盖 `out/`、`__pycache__` 等；`out/check.json`、`out/kappa.json` 为运行产物，不提交。

## 未验证

- `quarto render book/track-b`、生成章入 `book/track-b/_quarto.yml` 后的站点构建、Mermaid/表格视觉目检：未做（待三册首批本地 render 统一验证）。
- macOS/Linux、远端 CI：未验证。
- L3 Spark 地图只文档范围，未安装/未运行 Spark；未新增落盘数据集/数据登记条目。
- pandas/numpy 版本按基础册环境；跨机器版本差异未验证。
