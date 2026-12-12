# ch19 交付检查清单

- [ ] `python -m pytest -q` 通过；`test_practice.py` 的 4 条练习测试默认跳过。
- [ ] `ruff check .` 通过。
- [ ] `ruff format --check .` 通过。
- [ ] `python -m compileall -q .` 通过。
- [ ] `python main.py arrays` / `broadcast` / `image` 的确定性输出与 README 一致。
- [ ] `python main.py baseline` 与 `vectorized` 的均值/异常计数一致（`same_result=True`）。
- [ ] `benchmark` 记录了本机量级和 NumPy 版本；没把性能写进 pytest 断言。
- [ ] `products.csv` 仍是 8 行 5 字段；SP007 是“面议”。
- [ ] 100 万条价格标“合成价格序列，不是平台历史数据/真实规模”；
      4×6 矩阵和合成图标“教学构造”。
- [ ] `exports/`、`data/sample_image.png` 没有进 Git。
- [ ] README 的安装/运行命令可照着做；Windows 优先，macOS/Linux 标未验证。
- [ ] `review-record.md` 写清意图、改动、跑了什么、没跑什么、残余风险。
- [ ] 不把 NumPy 说成“一定更快”或“并发”；不教 `np.dot`/矩阵乘法/Pandas。
