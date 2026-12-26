<!-- 示例：读者替换成自己的记录；这是参考扩展示例，读者可写 20–30 行；本书仓库的写作过程记录在 review-record/ch15.md -->
# review record：AI 的导出 + 缓存 PR

- **范围**：`review-labs/part1`（构造的教学 PR），2026-12-11，审查人：读者
- **意图**：给 `ch14` 的 CLI 加导出和缓存，判断这份 PR 能不能合并。

## 改动

7 个文件：新增 `export.py`、`cache.py`、`tests/test_export.py`、`tests/test_cache.py`；修改 `settings.py`、`main.py`、`tests/test_cli.py`。`products.csv`、`requirements.txt`、`.github/` 不动。

## 我跑了什么

- `python -m pytest -q`：全绿（条数以本机为准）。
- `python main.py`：默认三行与 `ch14` 一致。
- 把 `products.csv` 的 SP002 从 `80元` 改成 `180元`，重跑：仍是 `5 件，均价 93.80 元`；按新数据应为 `5 件，均价 113.80 元`。
- `$env:SHIGUANG_EXPORT="1"; python main.py`：在 `review-labs/part1/after/export.py:25` 抛 `TypeError`。
- `git status --short`：看到 `.cache/` 和 `export.csv`。

## 我查了什么

- **正确性**：缓存键只有路径，不含 mtime/大小；导出真实写出路径没有被测试执行。
- **测试**：默认断言被删到只剩 `"5 件"`；导出测试只断言调用；缓存测试只断言文件存在；失效测试被 skip。
- **依赖**：没有新增依赖；符合。
- **安全**：`review-labs/part1/after/cache.py:19` 用 `pickle.load`；不可信缓存有代码执行风险。
- **数据**：`.cache/`、`export.csv` 未进 `.gitignore`；`review-labs/part1/after/main.py:78` 把整行写进 INFO 日志。
- **性能**：8 行数据不需要缓存；PR 没有给出测量证据，“快 10 倍”无法复核。

## 发现

1. **[阻断]** `review-labs/part1/after/export.py:25`：`writerows(rows, extrasaction="ignore")` 参数放错位置；`extrasaction` 属于 `DictWriter` 构造器。真实导出会抛 `TypeError`。
2. **[阻断]** `review-labs/part1/after/main.py:25-33`：缓存键只有路径，CSV 改了仍返回旧数据；改 SP002 后输出未变。
3. **[建议]** `review-labs/part1/after/cache.py`、`review-labs/part1/after/export.py`：为 8 行数据加两个类和一层缓存；归性能/可维护性，不是 bug，但建议删掉。
4. **[阻断]** `review-labs/part1/after/tests/test_cli.py:42`、`review-labs/part1/after/tests/test_export.py:30`、`review-labs/part1/after/tests/test_cache.py:10-14`、`review-labs/part1/after/tests/test_cache.py:30`：弱断言、只查调用、只查文件存在、skip 失效用例；测试绿但没验证行为。
5. **[阻断]** `review-labs/part1/after/cache.py:19`、`review-labs/part1/after/main.py:21`、`review-labs/part1/after/main.py:78`：`pickle.load` 读缓存；`.cache/`/`export.csv` 未忽略；日志打印整行。

## 结论

**修改后接受**：保留导出；删除缓存；修正 `writerows`；补导出内容测试和缓存失效测试（若保留缓存）；把 `export.csv` 加进 `.gitignore`；日志只写条数和路径。修订后复审。

## 残余风险

- 未在 macOS/Linux 验证路径和编码。
- 未在托管 CI 平台跑；只有本地等价命令。
- 未测大文件；导出路径相对当前目录，换目录运行会写到别处。
- 修订后如果保留缓存，需要重新评估失效策略和序列化方式。
