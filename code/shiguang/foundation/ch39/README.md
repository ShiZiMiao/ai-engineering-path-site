# 第 39 章：GPU 与显存基础

本目录是《AI 工程之路》第 39 章的示例代码。它用一个小型
MLP 和 64 维合成特征，把 GPU/显存这条线跑成可复跑的读数：设备信息、
四笔主账估算、CPU/GPU × batch 吞吐、AMP、梯度累积、OOM 排查与 profiling。

主线 CPU 可跑；GPU 分支在 Linux + NVIDIA H20-3e GPU0（PyTorch 2.15.0+cu132，单次读数，非横评）实跑过，其他显卡/平台未验证；不写跨卡加速比。

## 文件

- `data.py`：64 维合成审核特征与二分类标签；seed 固定；train/val 切分；
- `model.py`：`AuditMLP`（可配置 `in_dim`/`hidden`/`depth`），无 BN/Dropout；
- `vram.py`：参数/梯度/优化器状态/激活值/临时开销的估算；
- `train.py`：`resolve_device`、AMP 训练步、梯度累积、benchmark、profiler；
- `main.py`：命令行入口（见下）；
- `practice.py`：5 个必做 TODO + 3 个 L3 TODO（正文必做 1/3/5 要补对应 TODO 并删 skip）；
- `tests/`：数据、模型、四笔主账、累积等价、benchmark smoke、练习 skip；
- `make_figures.py`：4 组 light/dark SVG 生成器；图 3 读取实测 CSV，无 CSV 用书中 CPU 读数；
- `DATA_NOTES.md`：数据口径、seed、形状与用途；
- `CHECKLIST.md`、`review-record.md`：工程门与审查记录。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

先装 PyTorch。CPU 版：

```powershell
python -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
```

CUDA 版：打开 <https://pytorch.org/get-started/locally/>，选对应 CUDA 版本，
复制页面给出的安装命令；不要从旧博客抄 `--index-url`。

再装本章依赖：

```powershell
python -m pip install -r requirements.txt
```

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` 不锁 `+cpu` 构建变体；CPU/CUDA 用哪条安装命令由你按官方
selector 决定。运行时不联网；本章没有 API key。

## 命令与预期输出

### `python main.py device-report`

打印 `torch` 版本、`cuda.is_available()`、卡数/名称/总显存/capability。
无 CUDA 时打印 `cuda device count: 0`、`GPU fields: n/a`，并提示 CPU 可完成
哪些命令。作者在 H20-3e GPU0 复跑：`torch 2.15.0+cu132`、`cuda available: True`、`device 0: NVIDIA H20-3e`、`total memory: 143426 MB`、`capability: 9.0`。

### `python main.py vram-budget --batch-sizes 8,128,512`

打印默认模型（约 2.1M 参数）在 FP32/Adam 下的四笔主账 + 临时开销估算：

```text
batch  params_MB  grads_MB  optimizer_MB  activations_MB  overhead_MB  total_MB
    8        8.3       8.3          16.5             0.2          5.0      38.2
  128        8.3       8.3          16.5             3.0          5.4      41.5
  512        8.3       8.3          16.5            12.0          6.8      51.8
```

加 `--amp` 只把激活值按 FP16 估算；参数/梯度/优化器状态仍按 FP32。
加 `--measure` 会在 CUDA 上跑一步并打印 `max_memory_allocated` 与差额；
无卡时跳过。

### `python main.py bench --device cpu --batch-sizes 8,32,128 --steps 20`

打印 CSV：

```text
device,batch,amp,step_ms,samples_per_s,peak_mem_mb,status
cpu,8,False,7.423,1077.8,n/a,ok
cpu,32,False,8.005,3997.7,n/a,ok
cpu,128,False,14.471,8845.0,n/a,ok
```

有 GPU 时加 `--device cuda`；读数记录环境行。作者在 Linux + H20-3e GPU0（PyTorch 2.15.0+cu132，seed=303，20 步，单次，共享卡）复跑：`cuda,8,False,1.367,5852.6,65.1,ok`；`cuda,32,False,2.883,11099.8,65.2,ok`；`cuda,128,False,1.040,123059.6,66.3,ok`。单次抖动明显（32 比 8 慢、128 最快），只作环境参考，不写跨卡加速比；其他显卡/环境未验证。加 `--csv artifacts/ch39_bench_cpu.csv` 可写文件。

### `python main.py grad-accum --micro-batch 8 --accum 4 --samples 256`

直接比较 `batch=8×4` 与 `batch=32` 的 `.grad`；只取一个有效 batch（32 条），
`--samples 256` 只用于生成/校验数据：

```text
large_batch=32  micro_batch=8  accum=4  bug=none  grad_max_abs_diff=1.583e-08
PASS: 梯度一致（float32 求和顺序差异可忽略）
```

判据 `grad_max_abs_diff < 1e-4`；失败先查 loss 是否除以 `accum`、
`zero_grad()` 位置与数据顺序。练习：补完 `practice.py` 的
`optimizer_steps_todo`/`accumulation_equivalent_todo`，再删
`tests/test_practice.py` 对应 skip。
环境：Windows 10.0.26300 x64；PyTorch 2.15.0+cpu；seed=303；2026-12-14；
CPU 型号未采集；读数仅作示例。加 `--bug zero-grad` 可复现“每个微批都清零”的
错误：`grad_max_abs_diff` 会明显大于 1e-4，命令以 FAIL 退出；去掉即恢复。

### `python main.py amp-compare --batch-size 128`（仅 CUDA）

对比 FP32 与 AMP 的 `step_ms`、`peak_MB`、`loss`。无 CUDA 时打印 skip。作者在 H20-3e GPU0（batch 128，单次）复跑：FP32 `step_ms=2.721`、`peak_MB=66.3`、`loss=0.6990`；AMP `step_ms=2.960`、`peak_MB=65.6`、`loss=0.6990`；小模型上 AMP 不保证更快。其他显卡/环境未验证；无卡读者读代码、解释预期即可，不阻塞 L2。

### `python main.py oom --cap-mb 512`（仅 CUDA）

用 `set_per_process_memory_fraction` 在分配模型前限流，触发 OOM 后按
“减 batch → AMP → 累积 → 释放中间量 → checkpointing → 碎片/allocator”
的顺序修复；不实际吃满整卡。无 CUDA 时打印 skip。作者在 H20-3e GPU0 复跑 `--cap-mb 512`：捕获 OOM 后修复分支 `micro_batch=64 accum=4 amp=True loss=0.6920 peak=63.2 MB <= cap=512 MB`，PASS。

### `python main.py profile --device cpu --steps 5`

打印 `torch.profiler` 的 top-10 表；CPU 看 `self_cpu_time_total`，GPU 看
`self_cuda_time_total` 与 H2D 拷贝。本机 5 步 CPU 的 top 是
`aten::mm` 32.15%、`aten::addmm` 17.27%、`Optimizer.step#Adam.step` 6.45%；
`sigmoid` 2.34% 排第 10，`BCEWithLogitsLoss` 未进 top 10。op 名随版本变。作者在 H20-3e GPU0 复跑 `--device cuda --steps 5`：CUDA 列里 `Optimizer.step#Adam.step`、`aten::mm`/`aten::addmm` 与 GEMM kernel 占主要时间；共享卡单次读数只作参考，其他显卡/环境未验证。

## 测试与工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
python -m pytest -q
```

`tests/test_practice.py` 默认全部 skip；做完一个 TODO 就删对应 skip。
GPU 相关测试用 `skipif` 跳过；CI 只覆盖 CPU 路径。

## 数据边界

`data.py` 的 64 维特征是运行时生成的**合成教学数据**，不是拾光集市平台
数据，也不对应真实字段；不写入 `docs/case-shiguang.md`，不新增案例圣经
§6.x。seed、形状、用途见 `DATA_NOTES.md`。

## 时效

本章原理层（GPU/CPU 分工、四笔主账、AMP/累积、OOM 顺序）可长期使用；
工具层（PyTorch CUDA/AMP/profiler API、免费 GPU 额度）会变。写作时主流
做法是 PyTorch 2.x + `torch.amp` + `torch.profiler`；请查官方文档与平台
当前说明。
