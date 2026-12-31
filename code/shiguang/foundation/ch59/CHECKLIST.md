# 第 59 章工程门清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

- [ ] `python main.py serve` 能起服务，终端打印 `http://127.0.0.1:8765`
- [ ] `python main.py get SP001` 返回 `status=200 content_type=application/json; charset=utf-8` 与 `price_yuan=300`
- [ ] `python main.py list --category 数码 --max-price 200` 返回 `total=1` 与 SP008
- [ ] `python main.py post SP003 --quantity 2` 返回 `total_yuan=900`
- [ ] `python main.py auth` 依次输出 401 / 401 / 200
- [ ] `python main.py stream "机械键盘 九成新"` 有 4 段 `data:` 与 `[DONE]`
- [ ] `python main.py slow` 输出 `Timeout`；`python main.py slow --timeout 5` 输出 `status=200`
- [ ] `python main.py errors` 配好 key 时覆盖 400/404/409/429/500；未配 key 时覆盖 400/404/429/500
- [ ] `pytest` 通过（临时端口、注入 key，不依赖本机 `.env`；`conftest.py`/`pythonpath` 已配置）
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .` 通过
- [ ] `.env` 未入库；仓库只有 `.env.example` 占位
- [ ] 日志/URL/错误体不出现 key
- [ ] README 按命令能在 5 分钟内跑通
- [ ] `review-record/chl23.md` 已写；未跑项以 RUNS/CI 记录为准
