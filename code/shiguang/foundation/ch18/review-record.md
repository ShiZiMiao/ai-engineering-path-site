# ch18 代码 review record

> 本文件是参考实现的维护者审核记录，不是读者作业模板；读者交付只写“我跑了什么 / 哪些通过 / 哪些没验证”三行。

- 日期：2026-12-11
- 范围：`code/shiguang/foundation/ch18/` 参考实现（第 18 章《类型系统进阶与重构》）
- 仓库级审核记录：`review-record/ch18.md`

## 意图

用同一份 8 行商品表，先保留一段带坏味道的 `legacy_report.py`，再用 TypedDict、Protocol、泛型和小步重构得到 `report.py`；让读者看见“注解只是契约，mypy 才会检查”，并知道 mypy 不能替代测试与运行时校验。legacy 是构造的对照基线，不绑定 P1，不新增案例事实。

## 改动

- 新建 `models.py`：`RawRow`/`SummaryDict`、`Product`/`Summary`、`parse_price`。
- 新建 `sources.py`：`RowSource` Protocol、`CsvSource`、`ListSource`、`to_raw_row` 边界校验。
- 新建 `report.py`：`load_products`、`summarize`、`print_rows`、`summary_to_json`、`index_products`。
- 新建 `iterutils.py`：`index_by[T]`、`first[T]`（overload，L3）。
- 新建 `legacy_report.py`：故意保留长函数、布尔开关、重复解析、魔法数、可变默认参数。
- 新建 `main.py`、`practice.py`、`products.csv`、`tests/`、`README.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`、`.github/workflows/ci.yml`。
- 未改 `ch17` 及更早章节、`book/_quarto.yml` 以外的正文、发布配置与 `published.txt`。

## 我跑了什么

**未运行。** 本会话 Bash/Python/Quarto 执行权限未授予，以下命令均未启动：

- `python -m pytest -q`
- `ruff check .`
- `ruff format --check .`
- `python -m compileall -q models.py sources.py report.py iterutils.py main.py practice.py legacy_report.py tests`
- `python -m mypy`
- `python -m mypy --strict legacy_report.py`
- `python legacy_report.py`、`python main.py typed`、`python main.py demo`
- `quarto render book`

因此本记录不签“测试全绿”，也不把 README/正文里的命令当成已通过。mypy 的条数与报错类别也未记录；需要本机复跑后按实际输出补。

## 我查了什么

- 导入/调用关系：`main.py` → `report.py` → `models.py`/`sources.py`/`iterutils.py`；生产模块不导入 `legacy_report.py`；无循环导入。
- mypy 范围：`[tool.mypy] files` 只列 `models.py`、`sources.py`、`report.py`、`iterutils.py`、`main.py`；legacy/tests/practice 排除。
- Protocol：`CsvSource`/`ListSource`/`FakeSource` 都不继承 `RowSource`，靠结构匹配；`to_raw_row` 在 CSV 边界校验 5 个字段。
- TypedDict：`RawRow`/`SummaryDict` 运行时仍是 dict；`cast(RawRow, values)` 只在已校验的边界使用。
- 泛型：`index_by` 用 `TypeVar` 保留元素类型；`first` 用 `@overload`，空序列是前置条件，运行时没有重载。
- 重构/parity：legacy 与 typed 的正常 8 行、`--verbose` 输出应一致；parity 测试显式传 `[]`，不触发可变默认参数。
- bug：`build_report(..., rows=[])` 的可变默认参数单独写测试，正文标“修 bug 不是重构”。
- 案例口径：只用 §6.1 的 5 个字段；SP007 面议解析为 `None`；不改 `case-shiguang.md`。
- 行宽：`.py` 无超过 100 字符的行（人工复核）；`ruff format` 未运行，格式以本机为准。

## 发现

- 静态检查未发现导入错误、悬空引用或禁用依赖。
- 运行时行为、测试条数、ruff/format/compileall/mypy 结果、Mermaid 渲染均未验证。
- `mypy --strict` 未运行，具体条数与报错类别待本机复跑后记录；不在记录里预设类别。
- CI 文件位于章节目录，GitHub Actions 不会自动读取；文件已写说明，若要真正运行需放入仓库根 `.github/workflows/` 或由根 workflow 调用。
- `requirements.txt` 的 mypy 用范围 `>=1.11,<2`，未在本机锁死；PEP 695 支持需按实际安装版本核对，正文标“未验证”。

## 结论

主编审核与读者试读通过，评审收敛；可预览/待发布。代码结构、类型范围、案例口径与跨章承诺已人工复核；运行时验证未完成（本会话执行权限未授予）。不能称为“测试通过”。未 commit、未发布。

## 残余风险

- `pytest`/`ruff`/`mypy`/`compileall` 可能在 3.12 本机报出未发现的格式、导入或类型错误。
- `first` 的 overload 实现返回 `object`，mypy 版本差异可能导致重载一致性检查不同；以本机输出为准。
- `csv.DictReader` 的静态类型与运行时形状可能随 Python 版本变化；`to_raw_row` 已做边界校验，但未实测空文件/缺列/多余列。
- Windows 与 macOS/Linux 的路径、编码、换行未做跨平台实测。
