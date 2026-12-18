# ch18 最小工程规范清单

> 当前参考实现状态：静态项已做，运行时项未验证。证据与残余风险见 `review-record.md`；“已做（静态）”不代替读者本机复跑。

| 项 | 状态 | 证据 |
|---|---|---|
| 新 venv 按 README 从零跑通，legacy/typed 输出一致 | 未验证 | 本机未执行；命令见 README §3–§4 |
| `requirements.txt` 列 pytest/ruff/mypy | 已做（静态） | `requirements.txt`；mypy 用范围，未在本机锁死 |
| `.env` 不进 Git，无硬编码密钥 | 已做（静态） | `.gitignore`；代码无密钥 |
| 服务代码不 print 业务结果；`--verbose` 只走入口 | 已做（静态） | `report.py` 的 `print_rows` 只由 `main.py` 调用 |
| 5 个生产模块有类型注解；`mypy` 只查这 5 个 | 已做（静态） | `pyproject.toml` 的 `[tool.mypy] files`；mypy 未运行 |
| `legacy_report.py` 是故意保留的反例，不在 strict 范围 | 已做（静态） | `pyproject.toml`；README §5 |
| 生产模块不导入 `legacy_report.py` | 已做（静态） | `main.py`/`report.py` 无该导入 |
| `tests/` 覆盖解析、边界、parity、bug 记录、泛型工具 | 已做（静态） | `tests/`；pytest 未运行 |
| 可变默认参数单独红/绿、单独修 | 已做（静态） | `tests/test_legacy_parity.py`；正文 §6/§7 |
| `python -m pytest -q` 全绿（练习测试 skip） | 未验证 | 本机未执行 |
| ruff/format/compileall 通过 | 未验证 | 本机未执行 |
| 章内 CI 与本地命令一致；平台限制有标注 | 已做（静态）/平台未验证 | `.github/workflows/ci.yml` 用 `windows-latest`；嵌套路径说明见文件头 |
| README 写清安装、命令、预期输出和未验证边界 | 已做（静态） | `README.md` §1–§8 |
| 没有 `.env`、密钥、`.venv`、日志进入 Git | 已做（静态） | `.gitignore` |
| 维护者 G8 review record 含意图/改动/跑过什么/查过什么/发现/结论/残余风险 | 已做 | `review-record.md`；不是读者作业模板 |
