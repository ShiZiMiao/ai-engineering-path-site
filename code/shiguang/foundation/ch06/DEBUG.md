# 调试记录：千分位价格被解析成 1.0

- **现象**：`products_new.csv` 跑完没有报错，但平均挂牌价只有 45.30 元，明显偏低。
- **复现命令**：`python repro.py`；最小输入是 `parse_price("1,299元")`。
- **预期 / 实际**：预期 `1299.0`，实际 `1.0`。
- **根因**：正则 `-?\d+\.?\d*` 在逗号处停止，`re.findall` 返回 `['1', '299']`；`parse_price` 取了第一个匹配 `'1'`。
- **修复**：先 `text.replace(",", "")` 去掉千分位逗号，再匹配数字。
- **回归测试**：`test_parse_price_thousands_separator`；运行 `python -m pytest -q` 应看到 6 passed（以本机为准；参考输出见正文 §5）。
- **影响**：8 行主表仍是 8 行 / 7 件 / 174.14 元；`products_new.csv` 的 3 行平均价从 45.30 元变为 477.97 元。
- **环境**：Python 3.12.x，Windows 11；pytest 版本见 `requirements.txt`。
