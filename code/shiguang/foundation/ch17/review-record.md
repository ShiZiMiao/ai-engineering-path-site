# ch17 代码 review record

> 本文件是参考实现的维护者审核记录，不是读者作业模板；读者交付只写“我跑了什么 / 哪些通过 / 哪些没验证”三行。

- 日期：2026-12-11
- 范围：`code/shiguang/foundation/ch17/` 参考实现（第 17 章《并发与异步》）
- 仓库级审核记录：`review-record/ch17.md`

## 意图

用同一份 8 行商品表模拟 8 次远程查询，对比串行、线程池、`asyncio` 与进程池，让读者看见“等待重叠”和“CPU 并行”的区别；同时用最小代码兑现第 11 章的锁、第 16 章的 `async with`，以及方向 A 第 5 章的 async generator/SSE 前置。查询是构造示例，不访问网络，不绑定 P1。

## 改动

- 新建 `fetch.py`：同步/异步模拟查询，可注入失败，标“构造示例”。
- 新建 `runners.py`：串行、线程池、async、进程池运行器；只读 `item_id`。
- 新建 `cpu_task.py`：纯 Python CPU 任务，供线程/进程对比。
- 新建 `async_patterns.py`：`async_timer`、`stream_details`、`heartbeat`。
- 新建 `thread_safety.py`：共享计数器竞态与 `Lock` 修复。
- 新建 `main.py`、`settings.py`、`products.csv`、`tests/`、`README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.env.example`、`.gitignore`、`.github/workflows/ci.yml`。
- 未改 `ch16`、其他章、`pipeline/`、发布配置与 `published.txt`。

## 我跑了什么

**未运行。** 本会话 Bash/Python/Quarto 执行权限未授予，以下命令均未启动：

- `python -m pytest -q`
- `ruff check .`
- `ruff format --check .`
- `python -m compileall -q main.py settings.py fetch.py runners.py cpu_task.py async_patterns.py thread_safety.py tests`
- `python main.py sequential|threads|async|stream|cpu|heartbeat`
- `quarto render book`

因此本记录不签“测试全绿”，也不把 README/正文里的命令当成已通过。

## 我查了什么

- 代码导入/调用关系、函数签名、`if __name__ == "__main__"` 守卫、进程池顶层可 pickle 函数人工复核。
- 行宽检查：`.py` 无超过 100 字符的行；`runners.py:54` 的列表推导已按 ruff/Black 折叠规则改为单行。
- 依赖检查：无 `requests`/`httpx`/`pytest-asyncio`；`requirements.txt` 只含 pytest/ruff 等开发依赖。
- 案例口径：只读 `item_id`，不读价格字段，不做业务推断；无新增案例角色/规则。
- 跨章承诺：第 11 章锁 → §6；第 16 章 `async with` → §5；第 23 章异步回链 → §4–§5；A5 async generator/SSE → §5。
- 结构：7 个内容 H2 + 章末块；图 17.1–17.2、表 17.1–17.5；A 册验收收窄为 1、4、5、8、9。
- 事实修正：删除“`Future` 在 GC 时 warning”的错误说法；`concurrent.futures.Future` 未取回的异常会被静默丢弃，只有 `asyncio.Task` 才可能记录 “Task exception was never retrieved”。
- 教学修正：L1 只做运行/读懂（必做 1、7），L2 才写 2–6；async generator 验收不再要求先读第 16 章；背压改为“独立生产任务/上游缓冲”的管道问题，不再说成 async generator 本身会自动堆积。

## 发现

- 静态检查未发现导入错误、悬空引用或禁用依赖。
- 运行时行为、测试条数、实际耗时、`ruff`/`format`/`compileall` 结果、Mermaid `gantt`/`flowchart` 的浅色/深色渲染均未验证。
- CI 文件位于章节目录，GitHub Actions 不会自动读取；文件已改为 `windows-latest` 并加说明，若要真正运行需放入仓库根 `.github/workflows/`。

## 结论

主编审核与读者试读已通过，评审收敛；静态检查通过，运行时验证未完成。可预览/待发布，但不能称为“测试通过”。未 commit、未发布。

## 残余风险

- `pytest`/`ruff`/`compileall` 可能在 3.12 本机报出未发现的格式、导入或测试失败。
- Windows `spawn` 进程池、`if __name__ == "__main__"` 守卫、低核机器上的进程收益未实测。
- `quarto render book` 与两张 Mermaid 图未做视觉门；`gantt` 可能拥挤或渲染失败，按任务书裁决退静态 SVG/表格。
- macOS/Linux 命令与 CI 平台未验证。
- 本章代码未发布；`code/shiguang/foundation/published.txt`、`book/_quarto-publish.yml` 未改。
