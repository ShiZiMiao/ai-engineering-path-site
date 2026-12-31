# 第 15 章代码审查记录

> 状态：**主编审核与读者试读通过；第 2 轮修改完成；调度方已于 2026-12-23 复跑工程门、离线 lab 与 Ollama 真机（Linux GPU + Windows CPU），结果见 `RUNS.md` 与 §9**。本写作环境未执行 Python/pytest/ruff；“我跑了什么”如实写“没有跑”；batch/quant 为**本机确定性模拟输出**（固定 seed），已回填正文/BENCH/§6.19；审核方 stub 实跑确认 `top_k=0` 与 `prefill_tokens_per_s=1000.0`。本环境尝试 `ruff`/`quarto --version` 被权限拦截，未跑。顶层记录：`review-record/chl15.md`。

## 1. 意图

用纯 Python + NumPy 与标准库，在 CPU 上把第 15 章的推理账本做成可跑的装置：

`kvlab`（prefill/decode 与 KV cache 计数）→ `batchlab`（连续批处理与 P50/P95）→ `quantlab`（位数、体积、误差）→ `localclient`（Ollama 流式计时）→ `costs`（$/1M tokens 与日账）。

三个离线 lab 与测试不联网；`ask/bench` 需要本机 Ollama；不训练模型、不下载 benchmark 题目。

## 2. 改动摘要

- 新增 `kvlab.py`、`batchlab.py`、`quantlab.py`、`localclient.py`、`stubserver.py`、`costs.py`、`main.py`。
- 新增 `configs/bench.json`、`configs/cost.json`、`configs/cost.example.json`。
- 新增 `tests/test_kv.py`、`test_batch.py`、`test_quant.py`、`test_client.py`、`test_cost.py`。
- 新增 `requirements.txt`、`pyproject.toml`、`README.md`、`BENCH.md`、`RUNS.md`、`CHECKLIST.md`、本记录。
- `docs/case-shiguang.md` §6.19 已登记（2026-12-15）；正文只引用读者可见的 `BENCH.md`。

## 3. 我跑了什么

**本写作环境没有跑任何 Python/pytest/ruff 命令，也没有安装或调用 Ollama。** batch/quant 的数值来自本机确定性模拟（固定 seed 可复现）；以下命令仍未在本环境运行：

- `python main.py kv` / `batch` / `quant` / `cost --example` / `all --smoke`
- `python main.py ask ...` / `bench --repeats 5`
- `python -m pytest`
- `ruff check .` / `ruff format --check .` / `python -m compileall -q .`

本记录不把静态核对写成运行通过；工程门待调度方实跑。本环境尝试 `ruff check .`、`py -3.12 -m ruff check .`、`quarto --version`，均被权限拦截；`compileall`/`pytest`/`quarto render` 未执行。

## 4. 我查了什么

- **导入与路径**：模块名与文件名一致；`main.py` 用 `Path(__file__).resolve().parent` 定位 `configs/`、`results/`。
- **KV 计数**：无 cache 每步投影 `t+1` 个位置，累计 `T(T+1)/2`；有 cache 每步 1 个，累计 `T`；表 15.2 的 2,080/8,256/32,896/131,328 与公式一致。
- **KV 显存**：`2 × layers × d_model × seq × batch × bytes`；示例 24 层、d=896、2048 tokens、fp16 = 176,160,768 B（168 MiB）。
- **批处理模型**：连续批处理（每步推进所有 active）；步时 `12 + 3×active` ms；容量 `max_batch / (72 × step)`；1/2/4/8 分别为 0.93/1.54/2.31/3.09 条/秒。本机确定性模拟值见 `BENCH.md` 与表 15.3（P95 依次 84.97/36.44/12.38/3.27 秒）。
- **量化**：per-channel 对称；int8 qmax=127、int4 qmax=7；零列 scale 置 1，避免除零；7B 的 14/7/3.5 GB 与位数换算一致。本机确定性模拟：int8 权重误差 0.0069、输出 cosine 1.0000；int4 为 0.1188、0.9933。
- **客户端**：Ollama 流式 NDJSON；TTFT 取第一个非空 `response`；TPOT 用 `(total-ttft)/(eval_count-1)`；tokens/s 用 `eval_count/(eval_duration/1e9)`；缺失指标不估算；`ask/bench` 支持 `top_k`/`stop`。
- **成本**：本地 decode-only `机时/(3600×decode token/s)×1e6`；日账另加 prefill `输入 token/prefill token/s`；API 输入/输出分别计价。示例参数下 decode-only 55.6 元/1M、一次评测 0.26 元（API）对 1,680 秒（本地，28 分钟）、日账 2.26 元对 12.33 元（4.11 小时，含 prefill）。
- **数据边界**：8 条 prompt 为合成文本；batch/quant 是本机确定性模拟输出（固定 seed 可复现），不是引擎实测；不写真实模型输出；不用于质量评测。
- **安全/隐私**：无密钥、无真实 PII；`stubserver` 只绑定回环地址。

## 5. 发现与处理

| 发现 | 处理 |
|---|---|
| 任务书把批处理描述为“吞吐换尾延迟” | 模拟后发现更准确的机制是“用 KV 显存换吞吐；P95 由容量余量与排队决定”。§3 按后者写，表 15.3 用容量与 P95 一起读；连续批处理也为 §8 的技术地图做了铺垫 |
| 静态“攒够一批再算”会让容量低于到达率 | 模拟器改为连续批处理（每步并入新请求），避免把离线批处理误当成服务端策略 |
| 量化感知速度不一定变快 | 正文明确“体积一定降，速度取决于运行时 kernel；CPU 上 int4 不一定更快”，不把量化写成免费加速 |
| 本地模型 tag 无法在写作环境核对 | 用 `qwen2.5:0.5b` 作示例 tag，正文与 README 标“写作时示例”；`RUNS.md` 加发布前核对 tag/digest/许可证 |
| Ollama 返回指标可能缺失 | 客户端缺失时返回 `None`，表格打印“—”，不用字符数估 token |

## 6. 结论

- 代码结构、公式与静态引用已核对；**写作阶段运行未验证**（调度方回填见 §9）。
- 本章最高状态：**可预览（待实跑回填）**；不进发布批次。
- G2（代码可运行）与 G6（工程门）写“未验证”；G3 的事实性链接与模型 tag 待发布前核对。

## 7. 残余风险

1. `batchlab` 是教学模型，参数（步时、输出长度分布）不代表任何引擎；读数只能读形状。
2. `quantlab` 是 per-channel 教学实现，不是 GGUF/GPTQ/AWQ；真实格式有 block-wise scale 与混合位数。
3. Ollama 的 API 字段与 CLI 输出可能随版本变化；正文以官方文档为准。
4. macOS 安装路径与命令输出未核对（作者当前无 macOS 环境）；Windows/Linux 已核对。

## 8. 发布前回填清单

- [x] 本机 `ollama --version`、`ollama run`、`python main.py bench`，回填 `RUNS.md`（Windows CPU 与 Linux GPU，见 §9）。
- [x] 核对模型 tag、digest、文件大小、许可证；正文不加具体许可证名。
- [x] 确认表 15.3/15.4 的本机复跑值与正文一致；表 15.6 用示例参数复算（含 prefill）。
- [x] `ruff`/`format`/`compileall`，把 G2/G6 改成“通过 + 日期 + 退出码”。
- [x] `quarto render`，双主题检查 4 张图（2026-12-23 本地 `quarto render book` 通过，目标页已生成）。

## 9. 调度方回填（2026-12-23）

- **环境**：Windows 11 家庭中文版 + i7-13620H（31.7 GiB RAM，CPU-only，Ollama 0.40.25 zip 解压到 `C:\Users\lecoo\AppData\Local\Programs\Ollama`）；Linux + NVIDIA H20-3e（仅 GPU0，Ollama 0.40.25，`CUDA_VISIBLE_DEVICES=0`、`OLLAMA_LLM_LIBRARY=cuda_v13`）。
- **模型**：`qwen2.5:0.5b`，digest `a8b0c5157701`，Q4_K_M，397 MB，494.03M 参数，许可证 Apache License 2.0（正文不写具体许可证名）。
- **工程门**：`pytest` 18 项通过；`ruff check .` All checks passed；`ruff format --check .` 17 files already formatted；`compileall -q .` exit 0（远端与 Windows 本机）。
- **离线 lab**：`kv`、`batch`、`quant`、`cost` 已复跑，读数与表 15.2/15.3/15.4/15.6 一致（`kv` 输出 `cache 前后输出一致: True`）。
- **真机 ask/bench**：Windows CPU 与 Linux GPU 均跑通，读数与 `RUNS.md` 一致；同 seed 在两条路径输出措辞略异，印证浮点/kernel 差异。
- **L3 llama.cpp（可选）**：llama.cpp `b13642` 在 Ubuntu CPU 上直接加载同一个 GGUF blob 并输出；读数记录在 `RUNS.md` §4，不做引擎横评。
- **G2/G6**：通过（2026-12-23，退出码 0）；**G3**：模型 tag/digest/许可证已核对；macOS 未验证（作者当前无 macOS 环境）。
