# C12 推理引擎与量化：分页 KV toy 分配器、toy 引擎调度、toy 量化误差、Speculative/TP 纸面模型与 benchmark 指标汇总

> **数据声明**：本目录 `fixtures/` 中的 KV 配置、请求队列、量化矩阵配置、Speculative/TP 参数与 benchmark 样本全部是**测试夹具，不是数据集；不用于业务读数**。`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics` 输出 `estimated: true` 与 `not_real_engine: true`，是 toy 模拟器或纸面模型（不是任何推理引擎、真实模型或 GPU 的实测）；全部只做机制演示，不是 vLLM/SGLang/TensorRT-LLM 等引擎实测。本目录不联网、不调用 GPU、不调用真实推理引擎或外部模型、不需要 API key；不提供真实引擎配置或真机脚本。

本目录是方向 C 第 12 章（C12）《推理引擎与量化》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c12
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。运行命令（`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试、`ruff`、只跑运行命令并标“未运行”。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c12`）执行。**所有参数必须显式传入，没有默认值**：`kvpool` 配置要 `block_size`、`num_blocks`、`bytes_per_token`、`max_seq_len`、`requests`；`engine` 要 `mode`、`chunked_prefill`、`chunk_size`、`prefix_cache`、`max_running_seqs`、`max_batch_tokens`、`prefill_cost_per_token_ms`、`decode_step_ms`、`requests`；`quant` 要 `rows`、`cols`、`seed`、`calib_rows`、`calib_seed`、`init_range`、`calib_range`、`outlier_channels`、`outlier_scale`、`fixed_input`、`scheme`、`scope`、`group_size`、`bits`、`method`、`gptq_feedback`、`awq_alpha`、`awq_eps`、`fp8_format`；`spec` 要 `gamma`、`accept_rate`、`draft_cost_ratio`；`tp` 要 `tp_size`、`model_params`、`param_bytes`、`kv_layers`、`kv_heads`、`head_dim`、`context_tokens`、`batch`、`kv_bytes`、`gkv_ratio`、`hidden`、`tokens_per_step`、`activation_bytes`、`layers`、`tp_allreduce_per_layer`、`compute_total_ms`、`bandwidth_gb_s`、`latency_ms`；`metrics` 要 `samples`、`concurrency_samples`、`gpu_util_samples`、`slo`。缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py kvpool --config fixtures/kvpool_ok.json
python main.py kvpool --config fixtures/kvpool_bad.json
python main.py engine --config fixtures/engine_ok.json
python main.py engine --config fixtures/engine_bad.json
python main.py quant --config fixtures/quant_ok.json
python main.py quant --config fixtures/quant_bad.json
python main.py spec --config fixtures/spec_ok.json
python main.py spec --config fixtures/spec_bad.json
python main.py tp --config fixtures/tp_ok.json
python main.py tp --config fixtures/tp_bad.json
python main.py metrics --config fixtures/metrics_ok.json
python main.py metrics --config fixtures/metrics_slo_fail.json
python main.py metrics --config fixtures/metrics_bad.json
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `kvpool --config fixtures/kvpool_ok.json` | 块大小 16、64 块、3 个请求、最大序列 512 | `ok` | 0 | `blocks_used`、`internal_waste_tokens`、`fragmentation_ratio`、`max_concurrency_paged` 与 `max_concurrency_contiguous` 对照、`total_kv_bytes_paged/contiguous` |
| `kvpool --config fixtures/kvpool_bad.json` | 4 块、请求长度非法 | `fail` | 1 | `failed` 含 `invalid_request_length:` 与 `insufficient_blocks` |
| `engine --config fixtures/engine_ok.json` | 连续批默认配置、7 个请求 | `ok` | 0 | `features`、每请求 `ttft_ms`/`tpot_ms`/`latency_ms`、分位数、`throughput_output_tokens_per_s` |
| `engine --config fixtures/engine_bad.json` | prompt 超 `max_batch_tokens` + 重复 ID + output_len=0 | `fail` | 1 | `failed` 含 `duplicate_request_id:`、`invalid_request_length:`、`prompt_exceeds_max_batch_tokens:` |
| `quant --config fixtures/quant_ok.json` | 8×8 toy 矩阵、1 个离群列 ×8、7 个 variants | `ok` | 0 | 主结果与 `variants` 各自 `bytes_per_param`/`effective_bytes_per_param`/`weight_rel_error`/`output_cosine`/`outlier_note` |
| `quant --config fixtures/quant_bad.json` | group_size=3 不整除 8、GPTQ-toy 配 group（非 per_channel） | `fail` | 1 | `failed` 含 `group_size_not_dividing_cols`、`gptq_toy_requires_per_channel` |
| `spec --config fixtures/spec_ok.json` | γ=4、accept=0.7、草稿成本 0.15 | `ok` | 0 | `expected_tokens_per_step`、`speedup`、`break_even_accept_rate`、`is_profitable` |
| `spec --config fixtures/spec_bad.json` | accept_rate=0 | `fail` | 1 | `failed` 含 `accept_rate_non_positive` |
| `tp --config fixtures/tp_ok.json` | 7B 构造配置、TP=2、8 KV 头 | `ok` | 0 | `weight_bytes_per_gpu`、`kv_bytes_per_gpu`、`comm_ratio`、`scaling_vs_tp1` |
| `tp --config fixtures/tp_bad.json` | TP=3 非 2 的幂、kv_heads 8 不能被 3 整除 | `fail` | 1 | `failed` 含 `tp_size_not_power_of_two`、`kv_heads_not_divisible_by_tp` |
| `metrics --config fixtures/metrics_ok.json` | 10 条样本（8 成功/1 失败/1 超时） | `ok` | 0 | 分位数、吞吐、并发、GPU 利用率均值/P95、`slo_pass=true` |
| `metrics --config fixtures/metrics_slo_fail.json` | 有效数据但阈值收紧 | `ok` | 0 | `slo_pass=false`、`slo_violations` 非空（不是夹具缺陷） |
| `metrics --config fixtures/metrics_bad.json` | success+timeout 同真、成功却零输出、queue>ttft | `fail` | 1 | `failed` 含 `success_and_timeout_both_true:MQB01`、`success_without_output_tokens:`、`queue_exceeds_ttft:MQB01`；fail 分支只返回计数（`n`/`n_success`/`n_timeout`/`n_fail`/`n_invalid`）与 `failed`/`slo_pass`/`slo_violations`，不输出分位数与率 |
| `check` | 内置断言 | — | 0 | `check: ok（6 组断言通过）` |

**统一状态与退出码**：所有数据子命令（`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics`）输出 JSON 到 stdout，`status` 取 `ok`/`fail`；`failed` 列失败项、`warnings` 列警告；所有数据子命令均输出 `estimated: true`、`model_kind`、`not_real_engine: true`、`assumptions`、`unverified`。`check` 只打印纯文本 `check: ok（6 组断言通过）`。退出码：`ok` → 0；`fail` → 1；参数/输入/夹具结构错误 → 2（stderr 打印 `error:`）。**`fail` 不是通过**；报告里不得把 `fail` 项写成 `pass`。

**关键字段口径**：

- `kvpool`：`blocks = ceil((prompt_len + output_len) / block_size)`；内部碎片 = `blocks_used × block_size − 总 token`；连续预留基线每请求预留 `ceil(max_seq_len / block_size)` 个块；`max_concurrency_paged` 按给定请求顺序依次准入直到块数不够；`max_concurrency_contiguous = min(请求数, num_blocks // 每请求预留块数)`。配置缺陷 `insufficient_blocks`、`invalid_request_length:<id>`、`request_exceeds_max_seq_len:<id>`、`duplicate_request_id:<id>` 判 `fail`；缺字段/非法参数退 2。
- `engine`：每调度步先继续已在 prefill 的请求（分块预填充），再按模式准入（continuous 每步可准入；static 只在 running 为空时准入）；`max_batch_tokens` 只约束每步 prefill token 总数；完成 prefill 的同一调度步产出第 1 个 token，`ttft_ms = prefill 完成时刻 − arrival_time`，`tpot_ms = (finish − ttft) / (output_len − 1)`（`output_len=1` 记 0.0）；步耗时 = `prefill_tokens × prefill_cost_per_token_ms +（本步有 token 产出时）decode_step_ms`；前缀复用命中条件为同 `prefix_id` 且已有请求完成过 prefill（含同一步内先完成者）。缺陷：`duplicate_request_id:<id>`、`invalid_request_length:<id>`、`shared_prefix_invalid:<id>`、`prompt_exceeds_max_batch_tokens:<id>`（未开分块预填充且 prompt > `max_batch_tokens`）判 `fail`。
- `quant`：对称量化 `qmax = 2^(bits−1) − 1`，scale = amax/qmax；非对称 `qmax = 2^bits − 1`，scale = (max−min)/qmax，零点 zp 截断在 [0, qmax]；per-tensor / per-channel（按列）/ group（按行、每 `group_size` 列一组）；`gptq_toy` 按列左到右量化并把残差以 `gptq_feedback` 反馈到下一列（要求 `scope=per_channel`；只做相邻列反馈，本夹具误差可能高于同粒度 RTN）；`awq_toy` 用校准输入平均绝对值作通道重要度，`scale_j = s_j^awq_alpha`，缩放后按 `scope/group_size` 做对称量化再除回（要求 `0 < awq_alpha ≤ 1`）；`fp8` 支持 `E4M3`/`E5M2`（`mantissa_bits` 3/2、`max` 448/57344、`min_exp` −6/−14），超范围截断并计数 `saturated_count`；`bytes_per_param = bits/8`（FP8 为 1.0），`effective_bytes_per_param` 另加每块 4 字节（非对称 8 字节）元数据，FP8 元数据为 0；`output_cosine` 是固定输入下原始输出向量 y 与量化后输出向量 y_hat 的余弦 cos(y, y_hat)（已截断到 [−1,1]，不是权重余弦，也不是模型质量）。缺陷：`group_size_not_dividing_cols`、`invalid_group_size`、`unsupported_bits:<bits>`、`gptq_toy_requires_per_channel`、`awq_alpha_out_of_range`、`unknown_fp8_format:<fmt>`（`method=fp8` 时）、`outlier_channel_out_of_range:<ch>` 判 `fail`。
- `spec`：按前缀接受、首次拒绝即停假设下，`expected_tokens_per_step = 1 + Σ_{i=1}^{γ} α^i = Σ_{i=0}^{γ} α^i = (1 − α^(γ+1)) / (1 − α)`（α=1 时为 γ+1）；`speedup = expected_tokens_per_step / (1 + γ × draft_cost_ratio)`；`break_even_accept_rate` 用二分法在 (0,1) 上求 `speedup = 1` 的 α（不可达时返 0.0 或 1.0）；`accept_rate ≤ 0` 判 `fail`（`accept_rate_non_positive`）；`speedup < 1` 记 warning `not_profitable`；`accept_rate` / `draft_cost_ratio` 越界按 `accept_rate_out_of_range` / `draft_cost_ratio_negative` 判 `fail` 并夹取到合法区间计算。
- `tp`：权重字节 = `model_params × param_bytes`，每卡按 `tp_size` 均分；KV 字节 = `2 × kv_layers × kv_heads × head_dim × context_tokens × batch × kv_bytes × gkv_ratio`，每卡按 `min(tp_size, kv_heads)` 均分；每卡每步计算 = `compute_total_ms / tp_size`；通信 = `tp_allreduce_per_layer × layers × (latency_ms + 消息字节/(bandwidth_gb_s×1e9)×1000)`，消息字节 = `hidden × tokens_per_step × activation_bytes × ring_factor(tp_size)`，`ring_factor = 2(N−1)/N`（N=1 时 0）；吞吐 = `tokens_per_step / (step_time_ms/1000)`（`tokens_per_step` 是 TP 组一次前向的全局 token 数，不再乘 tp_size）；`scaling_vs_tp1 = throughput(tp) / throughput(1)`；`comm_ratio = comm_per_step_ms / step_time_ms`。缺陷：`tp_size_not_power_of_two`、`kv_heads_not_divisible_by_tp`、`tp_exceeds_kv_heads` 判 `fail`。
- `metrics`：延迟分位数只用 `success=true` 且非 `timeout` 的样本（最近秩 nearest-rank：升序第 ceil(p/100×n) 个）；计数互斥：`n_success`（success 且非 timeout）、`n_timeout`（timeout 且非 success）、`n_fail`（非 success 且非 timeout）、`n_invalid`（success 与 timeout 同真的异常样本，正常为 0），`n = n_success + n_timeout + n_fail + n_invalid`；`success_rate = n_success/n`、`timeout_rate = n_timeout/n`；吞吐 = 成功样本 `output_tokens` 之和 / `window_s`（未给 `window_s` 时取成功样本最大 `latency_s`）；`concurrency_mean/max`、`gpu_util_mean/p95` 由显式采样列表算；SLO 键限 `ttft_p95_s`/`tpot_p95_s`/`latency_p95_s`/`success_rate_min`/`timeout_rate_max`/`gpu_util_max`，未知 SLO 键按参数/结构错误退 2 并打 `error:`；有效数据 SLO 不达标时 `status=ok`、`slo_pass=false`、`slo_violations` 非空；`fail` 分支只返回计数（`n`/`n_success`/`n_timeout`/`n_fail`/`n_invalid`）与 `failed`/`slo_violations`，不输出分位数与率。缺陷：`success_and_timeout_both_true:<id>`、`success_without_output_tokens:<id>`、`queue_exceeds_ttft:<id>`、`latency_less_than_ttft:<id>`、`gpu_util_out_of_range`、`duplicate_request_id:<id>` 判 `fail`。

## 3. 夹具声明

`fixtures/` 是**测试夹具，不是数据集；不用于业务读数**：

- `kvpool_ok.json`：`block_size=16`、`num_blocks=64`、`bytes_per_token=2048`、`max_seq_len=512`、3 个请求（RQ001–RQ003）；`kvpool_bad.json`：`num_blocks=4` 且含 `prompt_len=0` 请求；
- `engine_ok.json`：连续批、`max_running_seqs=4`、`max_batch_tokens=128`、prefill 0.1 ms/token、decode 步 1.0 ms、7 个请求（EQ01–EQ07，含一条长 prompt 与两条共享前缀 PX1）；`engine_bad.json`：prompt 200 > 128、重复 ID、`output_len=0`；
- `quant_ok.json`：8×8 toy 矩阵、`seed=41`、1 个离群列（索引 2，0 起，即第 3 列）×8、7 个 variants（整型 per-tensor/per-channel/group4/int8、FP8 E4M3、GPTQ-toy、AWQ-toy）；`quant_bad.json`：`group_size=3` 不整除 8、GPTQ-toy 配 `group`（非 `per_channel`）；
- `spec_ok.json`：γ=4、accept=0.7、草稿成本比 0.15；`spec_bad.json`：accept=0.0；
- `tp_ok.json`：7B 构造配置（32 层、kv_heads 8、head_dim 128、上下文 2048、batch 4、tokens/step 64、TP=2、带宽 900 GB/s、延迟 0.01 ms）；`tp_bad.json`：TP=3；
- `metrics_ok.json`：10 条样本（8 成功、1 失败、1 超时）、`window_s=5.0`、并发/GPU 利用率采样各 10 个、6 项 SLO；`metrics_slo_fail.json`：同样本但 SLO 阈值收紧；`metrics_bad.json`：success+timeout 同真、成功样本零输出、queue > ttft。

ID 用泛化前缀（`RQ`/`RQB`/`EQ`/`EQB`/`MQ`/`MQB`），不复用案例圣经已登记前缀，不含真实主机名、账号、模型名、引擎名或价格。改夹具做演练请先建 `out/` 目录（PowerShell：`New-Item -ItemType Directory -Force out`；bash：`mkdir -p out`；`out/` 已在 `.gitignore` 忽略），把夹具文件复制到 `out/` 改副本，不要改 `fixtures/` 源。

## 4. 模块分工

| 文件 | 作用 |
|---|---|
| `stats_util.py` | 最近秩分位数 `nearest_rank` 与算术平均 `mean`（空列表抛 `ValueError`） |
| `kv_pool.py` | toy 分页 KV 块分配器：块数、内部碎片/碎片率、块表与连续预留的并发上限对照、KV 字节 |
| `engine_sim.py` | toy 引擎调度模拟器：连续批/静态批/分块预填充/前缀复用的 TTFT/TPOT/分位数/吞吐/makespan |
| `quant_err.py` | toy 量化误差：RTN per-tensor/per-channel/group、对称/非对称、GPTQ-toy、AWQ-toy、FP8 E4M3/E5M2 与 variants 扫描 |
| `spec_decode.py` | 纸面 Speculative Decoding：期望每步 token、加速比、盈亏平衡接受率 |
| `tp_scale.py` | 纸面推理 TP：单卡权重/KV、通信与计算时间、吞吐、扩展与通信占比 |
| `metrics.py` | benchmark 指标汇总：分位数、吞吐、并发、GPU 利用率、成功率/超时率与 SLO 判定 |
| `main.py` | CLI 与统一退出码（`ok`→0，`fail`→1，参数/结构错误→2 且 stderr 打 `error:`） |
| `make_figures.py` | 生成 `book/track-c/assets/images/c12/` 下 2 对浅/深 SVG（纯字符串模板，不依赖 matplotlib） |
| `practice.py` | 4 个 TODO 练习入口；未实现时测试自动 skip |
| `tests/test_c12.py` | 软件测试：各子命令正常/缺陷分支、确定性、公式与字段、退出码 0/1/2、练习 skip |

## 5. 未验证

真实推理引擎（vLLM/SGLang/TensorRT-LLM/TGI/llama.cpp）的调度、分页 KV、前缀缓存与分块预填充；真实模型上的 GPTQ/AWQ/FP8 量化与效果复评；真实 Speculative Decoding 的接受率与加速；真实多卡推理 TP 与通信；真实服务端 benchmark 与 GPU 利用率；工程门 `pytest`/`ruff`/`compileall`/`quarto render` 的实际运行（离线环境 `pytest`/`ruff` 需联网安装一次，未运行就写“未运行”）；macOS/Linux 与远端 CI。
