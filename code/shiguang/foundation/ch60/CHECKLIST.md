# 第 60 章工程门清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `python -m compileall -q .`
- [ ] `pytest`（离线；不依赖网络/Ollama/API key）
- [ ] `python main.py eval --prompt v1` / `v2`（dev）输出与 RUNS.md 一致
- [ ] `python main.py eval --prompt v1 --split holdout` / `v2` 输出与 RUNS.md 一致
- [ ] `python main.py eval --prompt v2` 的 normal 切片 `needs_human=n/a`（不是 0.000）
- [ ] `python main.py tokens --turns 6 --max-prompt-tokens 700` 第 4 轮出现 `clipped dropped=...`（裁剪前约 451、打印约 396）
- [ ] `python main.py ask "SP001 还在吗？"` 打印 `request_messages`
- [ ] `python main.py ask "SP001 还在吗？" --system "你是客服助手，只回答价格。"` 的 `intent=price`
- [ ] `python main.py extract ... --mode wrong_type` 打印两次 `input_user/output/error` 后成功
- [ ] `python main.py extract ... --mode always_invalid` 打印三次尝试后降级
- [ ] `python main.py extract "SP001 能退款吗？"` 的 `needs_human=True`
- [ ] `python main.py extract "SP001 还在吗？13800000000"` 的 `redacted_input` 含 `[手机号]`、`budget_yuan=None`、`needs_human=True`
- [ ] `python main.py guard --output "地址：示例地址 A 栋 101"` 返回 `guard=block`
- [ ] `pytest tests/test_guard.py` 中 `身份证110101199001011234` 输出 `身份证[身份证]`、无残留
- [ ] 8766 被占用时 `serve` 打印端口启动失败并以非零退出；`pytest tests/test_port.py` 通过
- [ ] README 按命令能跑；`.env.example` 只含占位
- [ ] 仓库无真实密钥；`.env` 未入库
- [ ] `review-record/chl24.md`
- [ ] CI `ch60.yml`
- [ ] 未跑项以 RUNS/CI 记录为准；`--live` 未跑标“未实跑/待读者自测”
