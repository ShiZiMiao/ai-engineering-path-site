# 第 51 章代码检查清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：调度方 2026-12-23 已跑 Windows CPU 与 Linux GPU Ollama、离线 lab、`kv/batch/quant/cost` 与工程门；macOS 未验证（当前无 macOS 环境）。

## 1. 文件与职责

- [x] `kvlab.py`：有/无 cache 两条路径，输出一致性断言；KV 显存公式。
- [x] `batchlab.py`：连续批处理模拟；容量、吞吐、P50/P95；只用标准库。
- [x] `quantlab.py`：per-channel 对称 8/4-bit；体积、权重相对误差、输出 cosine。
- [x] `localclient.py`：只用标准库；流式解析、TTFT/TPOT/tokens/s；`top_k`/`stop` 选项；连接错误可行动。
- [x] `stubserver.py`：测试桩，不出现在正文。
- [x] `costs.py`：本地 decode-only、含 prefill 的日账与 API 公式；除零与负值校验。
- [x] `main.py`：`kv/batch/quant/ask/bench/cost/all/report`；`all --smoke` 离线。
- [x] `configs/bench.json`：8 条 prompt（`IP0001`–`IP0008`）；模型 tag 标示例。
- [x] `configs/cost.json` 默认 null；`cost.example.json` 示例参数。
- [x] `tests/`：KV 等价、分位数、量化误差序、客户端对 stub、成本已知值。
- [x] `README.md`、`BENCH.md`、`RUNS.md`、本文件、`review-record.md`。

## 2. 静态核对

- [x] 导入名与文件名一致；无第三方依赖除 numpy（测试用 pytest/ruff）。
- [x] `main.py` 用 `Path(__file__).resolve().parent` 定位配置与结果，可从本章目录运行。
- [x] 所有价格来自配置，代码中没有硬编码报价。
- [x] 三个 lab 不联网；`bench/ask` 才访问 `127.0.0.1:11434`。
- [x] `stubserver` 只绑定 `127.0.0.1` 的随机端口。
- [x] 错误信息给出下一步（启动 Ollama / 先跑离线 lab）。
- [x] 表格数字与 `docs/case-shiguang.md` §6.19 登记一致（batch/quant 本机确定性模拟；成本为示例参数算术）。

## 3. 未验证（见 RUNS/CI 记录（2026-12-23 核验））

- [x] `python main.py kv/batch/quant/cost`：本机已跑（kv 168.0 MiB；int4 rel_error 0.1188/cos 0.9933；cost --example 55.6 元/1M）。
- [x] `python -m pytest`：18 passed（本机实跑）。
- [x] `ruff check` All checks passed；`ruff format --check` 17 files；`compileall` 退出码 0（本机实跑）。
- [x] Ollama 安装、模型下载、`ask`/`bench` 的真机读数：Windows CPU 与 Linux GPU 均已跑（`RUNS.md`）。
- [x] Windows 安装路径与命令输出逐字核对（0.40.25）；Linux 已验证（0.40.25）；macOS 未验证（当前无 macOS 环境）。
- [x] `quarto render` 与 Mermaid/SVG 视觉门（本地 render 通过；双主题按 CI/页面核对）。

## 4. 发布前

- [x] 真机回填 `RUNS.md`（Ollama 版本、tag+digest、量化标签、硬件、退出码）。
- [x] 核对模型 tag/许可证；正文只保留“示例 tag”。
- [x] 确认表 15.3/15.4 的本机复跑值与正文一致；表 15.6 用示例参数复算（含 prefill）。
- [x] 本章已加入 `_quarto.yml`、`_quarto-publish.yml` 与 `published.txt`。
