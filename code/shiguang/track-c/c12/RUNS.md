# C12 运行记录

> 2026-12-28 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c12/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 17 passed、1 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 12` | 通过（8277 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/12-inference-engine-quantization.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 2026-12-29 真实 GPU 引擎实跑（调度方）

在 `SJFD01-ian` GPU0（≤24 GiB、`nice -n 19`、跑完停止并清理）上启动 Ollama 0.40.25（`OLLAMA_LLM_LIBRARY=cuda_v13`，127.0.0.1:11435），用 `qwen2.5:0.5b`（Q4_K_M，397 MB）做 1 次 warmup + 5 次测量的流式生成基准（prompt「用三句话解释量化对推理延迟和显存的影响。」，`num_predict=48`，temperature=0，seed=42）。

| 指标 | 5 次中位数（min–max） |
|---|---|
| TTFT | 0.0073 s（0.0070–0.0099） |
| 总时延 | 0.2801 s（0.2772–0.2826） |
| 生成吞吐 | 176.61 tok/s（176.41–178.22） |
| TPOT | 5.78 ms（5.73–5.79） |
| prompt / eval token 数 | 42 / 48 |
| 进程 GPU 显存 | 1256 MiB |

边界：这是 Ollama（llama.cpp 后端）在真实 GPU 上跑 Q4_K_M 小模型的推理基准；未测 vLLM/SGLang、其他量化格式（GPTQ/AWQ/FP8）或多卡 TP，相关引擎结论仍按 L3 地图与未验证标注。

## 未验证

vLLM/SGLang/llama.cpp 直接基准与其他量化格式真机（L3 地图；Ollama Q4_K_M 真机基准见上）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
