# REVIEW-NOTE（示例）

> 示例：读者替换成自己的记录；示例数值按代码与第 13 章口径推导，待本机复跑。本书仓库的写作过程记录在 `review-record/ch14.md`；第 15 章使用完整 `review-record.md`。

- **意图**：在 ch14 加 `SHIGUANG_CATEGORY` 品类筛选，默认行为不变。
- **改动**：`settings.py` 加 `category()`；`report.py` 加 `filter_by_category()`；`main.py` 加品类行；
  `tests/test_category.py` 新增；`tests/test_cli.py` 隔离品类变量；`README.md`/`.env.example` 更新。
- **我跑了什么**：`python main.py` → 5 件/93.80；`SHIGUANG_CATEGORY=数码` → 品类 1 件/199.00；
  `家电` → 0 件/0.00 + stderr warning；300+数码 → 品类 2 件/249.50；
  `pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q main.py settings.py logging_setup.py report.py models.py tests` 全绿；`drafts` 单独 `python -m compileall -q drafts`。
- **结果**：四条 stdout 与预期一致；默认三行与 ch13 逐字一致。
- **偏差与处理**：第一版默认 200→300 且改了测试断言；未知品类 `or rows` 返回全部。
  已恢复默认值与旧断言，删掉 `or rows`，补家电用例。
- **结论与残余风险**：可合并；品类名先 `strip()` 首尾空格再精确匹配；未做大小写、别名或内部空格归一；CI 未在托管平台验证。
