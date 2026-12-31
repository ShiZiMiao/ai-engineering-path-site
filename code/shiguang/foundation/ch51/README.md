# 第 51 章 推理与本地模型部署：实验代码

本章代码在普通 CPU 上用 NumPy 与标准库演示五件事：

1. `kvlab.py`：同一个小注意力，有/无 KV cache 的计算量与墙钟，验证两条路径输出一致。
2. `batchlab.py`：一个连续批处理的确定性模拟器，读吞吐与 P50/P95，说明批处理用 KV 显存换吞吐。
3. `quantlab.py`：per-channel 对称 int8/int4 量化，读体积、相对误差与输出相似度。
4. `localclient.py`：只用标准库调用 Ollama 的 `POST /api/generate`，记录 TTFT/TPOT/tokens/s。
5. `costs.py`：本地 decode-only 的 $/1M、含 prefill 的一次评测与一天工作量成本。

三个离线 lab 与测试不需要 GPU、不联网、不下载模型。§5 的本地对话与 §6 的 benchmark 需要本机装 Ollama 并下载一个 0.5B 级模型（数百 MB，按模型页为准）。

## 文件

```text
ch15/
├── kvlab.py            # 有/无 KV cache 的小注意力
├── batchlab.py         # 连续批处理模拟：吞吐、P50/P95
├── quantlab.py         # per-channel int8/int4 量化
├── localclient.py      # Ollama HTTP 客户端（标准库）
├── stubserver.py       # 测试用假 Ollama，不进入正文
├── costs.py            # 成本公式
├── main.py             # CLI
├── configs/bench.json  # 8 条固定 prompt、参数、模型 tag
├── configs/cost.json   # 价格与机时（默认 null）
├── configs/cost.example.json
├── tests/
├── requirements.txt
├── pyproject.toml
├── BENCH.md            # benchmark 协议
├── RUNS.md             # 运行记录（batch/quant 已出数；其余待复跑/待回填）
├── CHECKLIST.md
└── review-record.md
```

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch51
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行（不需要 Ollama）

```powershell
python main.py kv
python main.py batch
python main.py quant
python main.py cost --example
python main.py all
```

一次跑完离线部分：

```powershell
python main.py all
```

CI/快速检查：

```powershell
python main.py all --smoke
```

## 本地模型（需要 Ollama）

1. 从 <https://ollama.com/download> 安装 Ollama；安装后重开终端，确认：

   ```powershell
   ollama --version
   ```

2. 拉一个 0.5B 级模型并对话（tag 是写作时示例，以官方模型页为准）：

   ```powershell
   ollama run qwen2.5:0.5b
   ```

3. 记录模型资产四件事：

   ```powershell
   ollama list
   ollama show qwen2.5:0.5b
   ```

   记下 tag、量化标签、文件大小与许可证（许可证看模型页）。

4. 用固定参数复现一条输出：

   ```powershell
   python main.py ask --prompt "把下面商品写成不超过 20 字的标题：机械键盘，九成新，青轴，箱说全。" --temperature 0 --max-tokens 64 --seed 42
   ```

   `ask` 与 `bench` 还支持 `--top-k` 和 `--stop`（`--stop` 可重复），选做里比较 top-p/top-k 时直接用。

5. 跑 benchmark：

   ```powershell
   python main.py bench --repeats 5
   ```

   结果写入 `results/bench.jsonl`；`--base-url` 默认 `http://127.0.0.1:11434`。

## 预期输出

`kv` 打印每个长度的每步位置数、累计投影次数与两条路径的墙钟：

```text
T    positions(no cache, max)  positions(cache)  total(no cache)  total(cache)  ratio  no_cache_ms  cache_ms
64                         64                 1             2080            64     32.5          ...       ...
```

`batch` 打印批上限、容量、吞吐与分位数：

```text
max_batch  capacity(req/s)  throughput(tok/s)  p50_s  p95_s  mean_s  max_active
1                    0.93                ...    ...    ...     ...          ...
```

`quant` 打印位数、每参数字节、0.5B/7B 体积、相对误差与 cosine：

```text
bits  bytes/param  0.5B_GB  7B_GB  rel_error  cosine_out
8             1.0      0.50    7.00      ...     ...
```

`cost --example`：

```text
本地 decode-only: 55.6 元/1M 输出 tokens
一次 240 条评测（API，输入+输出）: 0.26 元
一次 240 条评测（本地，prefill+decode）: 1680 秒（28 分钟）
日账: API 2.26 元；本地机时 12.33 元（4.11 小时，含 prefill）
```

这些数值是配置中的示例参数与本机确定性模拟输出，换参数/实现会变；不是任何厂商报价或引擎实测。

## 说明

- 表 15.3/15.4 的读数是本实现（`batchlab`/`quantlab`）的本机确定性模拟输出，固定 seed 可复现，换参数/实现会变；以本机 `python main.py` 输出为准。
- `bench` 是单机单用户读数，不是生产容量；质量评测回第 50 章。
- `stubserver.py` 只用于测试，不代表 Ollama 的完整行为。
- 不存密钥、不写真实用户数据；模型许可证以官方模型页为准。
