# 第 51 章运行记录

> 状态：**Ollama 真机（Linux + H20-3e 仅 GPU0；Windows CPU）已跑通 ask/bench；pytest/ruff/format/compileall 与 kv/batch/quant/cost 已复跑**。写作环境未执行命令；以下为调度方在远端与 Windows 本机实跑并回填的结果。

## 1. 计划与状态

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| 15-kv-01 | `python main.py kv --lengths 64,128,256,512` | 1503 | 已跑（本机 Windows CPU） | 每步位置数 64/128/256/512；cached 均 1；累计投影 2080/8256/32896/131328；`cache 前后输出一致: True`；exit 0 |
| 15-batch-01 | `python main.py batch --requests 120 --rate 3.0 --batch-sizes 1,2,4,8` | 1502 | 已复跑（本机 Windows CPU） | 本机确定性模拟（表 15.3）；capacity 0.93/1.54/2.31/3.09 req/s，throughput 66.7/110.7/163.3/205.8 tok/s；换参数/实现会变 |
| 15-quant-01 | `python main.py quant --bits 8,4 --size 256` | 1504 | 已复跑（本机 Windows CPU） | 本机确定性模拟（表 15.4）：8-bit 0.50/7.00 GB、rel_error 0.0069、cosine 1.0000；4-bit 0.25/3.50 GB、rel_error 0.1188、cosine 0.9933 |
| 15-cost-01 | `python main.py cost --example` | — | 已跑（本机 Windows CPU） | 55.6 元/1M 输出 tokens；240 条 API 0.26 元；本地 1680 秒；日账 API 2.26 元/本地 12.33 元；示例参数不是报价 |
| 15-ask-01 | `python main.py ask --prompt "..." --temperature 0 --max-tokens 64 --seed 42` | 42 | 已跑（Linux + H20-3e） | 需 Ollama；模型 `qwen2.5:0.5b`（digest `a8b0c5157701`，Q4_K_M，397 MB）；输出“九成新机械键盘，青轴箱说全，适合日常办公使用。”；`prompt_eval_count=56`、`eval_count=18`、`ttft_s=14.429`、`total_s=14.550`、`tpot_s=0.0071`、`tokens_per_s=142.29`、`prefill_tokens_per_s=194.78`（首次请求含加载与 GPU 发现） |
| 15-bench-01 | `python main.py bench --repeats 5` | 42 | 已跑（Linux + H20-3e） | 需 Ollama；`n=40`（warmup 2 不计入）；TTFT P50/P95=0.009/0.039 s；TPOT=0.006/0.009 s；tokens/s=180.240/183.581；prefill=10885.700/15246.015 tok/s；结果 `results/bench.jsonl` |
| 15-ask-02 | 同 ask 命令（`--base-url http://127.0.0.1:11436`，CPU） | 42 | 已跑（Windows 11 CPU） | 模型相同（digest `a8b0c5157701`）；输出“九成新机械键盘，青轴箱说全，适合日常使用。”；`prompt_eval_count=56`、`eval_count=17`、`ttft_s=2.643`、`total_s=2.884`、`tpot_s=0.015`、`tokens_per_s=70.92`、`prefill_tokens_per_s=253.56`（首次请求含加载；与 GPU 输出措辞略异，印证同 seed 不保证逐字相同） |
| 15-bench-02 | `python main.py bench --repeats 5`（`--base-url http://127.0.0.1:11436`，CPU） | 42 | 已跑（Windows 11 CPU） | `n=40`（warmup 2 不计入）；TTFT P50/P95=0.029/0.144 s；TPOT=0.015/0.020 s；tokens/s=66.950/78.929；prefill=3910.416/4735.046 tok/s；结果 `results/bench.jsonl` |
| 15-test-01 | `python -m pytest` | — | 通过（2026-12-23 远端与 Windows 本机） | 离线测试 18 项通过；两边均 exit 0 |
| 15-lint-01 | `ruff check .`；`ruff format --check .`；`python -m compileall -q .` | — | 通过（2026-12-23 远端与 Windows 本机） | All checks passed；17 files already formatted；远端 compileall exit 0 |

## 2. 真机记录（每条 bench 另填一张）

| run_id | Ollama 版本 | 模型 tag + digest | 量化标签 | 硬件（CPU/内存/系统） | 退出码 | 备注 |
|---|---|---|---|---|---|---|
| 15-ask-01 | 0.40.25 | qwen2.5:0.5b / a8b0c5157701 | Q4_K_M（494.03M 参数，397 MB） | NVIDIA H20-3e 140.1 GiB（仅 GPU0，可用 30.7 GiB）；Driver 595.91.07 / CUDA 13.2；Linux；1923 GiB RAM；Python 3.12.16 | 0 | 用户目录安装（未用 root）；`CUDA_VISIBLE_DEVICES=0`、`OLLAMA_LLM_LIBRARY=cuda_v13`、nice -n 19；llama-server 使用 CUDA0，runner VRAM 889.2 MiB |
| 15-bench-01 | 0.40.25 | qwen2.5:0.5b / a8b0c5157701 | Q4_K_M | 同上（仅 GPU0；`OLLAMA_KEEP_ALIVE=5m`，跑完停服务） | 0 | `n=40`；TTFT 0.009/0.039 s；TPOT 0.006/0.009 s；tokens/s 180.240/183.581（P50/P95）；prefill 10885.700/15246.015 tok/s |
| 15-ask-02 | 0.40.25 | qwen2.5:0.5b / a8b0c5157701 | Q4_K_M（494.03M 参数，397 MB） | Intel i7-13620H；31.7 GiB RAM；Windows 11 家庭中文版；无 NVIDIA GPU（CPU 推理） | 0 | zip 解压到 `C:\Users\lecoo\AppData\Local\Programs\Ollama`（未改系统 PATH/服务）；`OLLAMA_LLM_LIBRARY=cpu_avx2`、`OLLAMA_VULKAN=false`、`OLLAMA_HOST=127.0.0.1:11436`；server 日志 `inference compute library=cpu` |
| 15-bench-02 | 0.40.25 | qwen2.5:0.5b / a8b0c5157701 | Q4_K_M | 同上（Windows 11 CPU） | 0 | `n=40`；TTFT 0.029/0.144 s；TPOT 0.015/0.020 s；tokens/s 66.950/78.929；prefill 3910.416/4735.046 tok/s |

## 3. 发布前待办

1. Linux 真机（仅 GPU0）与 Windows 11 CPU 均已跑通 `ollama run`、`main.py ask` 与 `main.py bench`，上表已回填；`kv`/`cost`/`batch`/`quant` 已复跑。
2. 核对模型 tag 存在、digest、文件大小与许可证（以官方模型页为准）；正文只写示例 tag，不写具体许可证名。
3. Windows 安装路径与 `ollama --version` 已实测（0.40.25，`C:\Users\lecoo\AppData\Local\Programs\Ollama\ollama.exe`）；Linux 已实测（0.40.25）；macOS：代码门 `pytest`/`ruff`/`compileall` 已由 CI `macos-latest` 通过（2026-12-23），macOS 上 Ollama 安装路径与命令输出仍未验证（无 macOS 环境）。
4. 跑 `quarto render`，检查 Mermaid 与 SVG 在浅/深两套主题下的显示。
5. 把 review record 的 G2/G6 从“未验证”改成“实跑日期 + 环境 + 退出码”，并同步正文表 15.3/15.4/15.6 的读数。

## 4. L3 llama.cpp 实跑记录（可选，2026-12-23，Linux CPU）

- 用 Ollama 已下载的同一个 GGUF blob（`sha256-c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515`，Q4_K_M）直接跑 llama.cpp `b13642`（Ubuntu x64 CPU 包，`-t 8`、`nice -n 19`、`--temp 0 --seed 42 -n 64 -st`）。
- 输出：`九成新机械键盘，青轴箱说全，适合日常办公使用。`
- 终端读数：`Prompt: 220.5 t/s | Generation: 14.1 t/s`。这是 llama-cli 的单次 CLI 读数，与 Ollama `bench` 的 40 次分位数口径不同，只用于确认同一 GGUF 可被 llama.cpp 直接加载、输出与封装路径一致；不做引擎横评。
