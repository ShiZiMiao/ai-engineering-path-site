# 第 39 章数据与读数记录

## 1. 合成数据

- 名称：64 维合成审核特征（教学构造）。
- 生成：`data.make_audit_data(n_samples=4096, in_dim=64, seed=303)`。
- 形状：`x (n, 64)`、`y (n, 1)`；`float32`；标签 0/1。
- 生成方式：`x ~ N(0, 1)`；固定 teacher 权重 `w (64, 1)`；
  `logits = x @ w / sqrt(64) + 0.1 * N(0, 1)`；`y = 1[logits > 0]`。
- 切分：`split_data(..., val_ratio=0.2, seed=7)`，默认 3277/819；
  本章实验不依赖切分，只用它说明 train/val 口径。
- 边界：**不是拾光集市平台数据，不对应真实字段**；不写入
  `docs/case-shiguang.md`，不新增案例圣经 §6.x；只用于显存/吞吐/AMP/
  梯度累积的机制实验，不写模型能力结论。

## 2. 模型

- `AuditMLP(in_dim=64, hidden=1024, depth=3)`。
- 参数：2,166,785（`64×1024+1024` + 两层 `1024×1024+1024` + `1024×1+1`）。
- 隐藏层激活：Sigmoid（沿用第 1/2 章）；无 BN/Dropout，保证
  `grad-accum` 的 `batch=8×4` 与 `batch=32` 严格可比。
- 优化器：`vram-budget` 默认 Adam；`grad-accum` 不建优化器、不 step，只累积 `.grad`。

## 3. 四笔主账 + 临时开销估算（非实测）

默认 FP32/Adam、`activation_factor=2`、`overhead_ratio=0.15`：

| batch | params MB | grads MB | optimizer MB | activations MB | overhead MB | total MB |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 8.3 | 8.3 | 16.5 | 0.2 | 5.0 | 38.2 |
| 128 | 8.3 | 8.3 | 16.5 | 3.0 | 5.4 | 41.5 |
| 512 | 8.3 | 8.3 | 16.5 | 12.0 | 6.8 | 51.8 |

- 估算不是实测；差额来自模型对象、optimizer 状态、临时缓冲区、
  cuDNN workspace 与分配器保留。
- AMP 只把 `activation_dtype` 降到 FP16；参数/梯度/优化器状态仍按 FP32
  估算（master weights）。
- 2M 参数的小 MLP 里模型状态是大头；Transformer/CNN 的激活值会随
  batch/序列长度迅速变大（第 47 章 P2 再观察）。

## 4. 本机与 GPU 读数

写作会话阶段未执行 Python/pytest/Quarto（沙箱限制）；调度方于 2026-12-23 在 Windows CPU 与 Linux + H20-3e GPU0（PyTorch 2.15.0+cu132，单次，共享卡）复跑并回填；其他显卡/平台未验证。

### 4.1 CPU bench（20 步，warmup 5）

| batch | step_ms | samples_per_s | peak_mem_mb | status |
|---:|---:|---:|---|---|
| 8 | 7.423 | 1077.8 | n/a | ok |
| 32 | 8.005 | 3997.7 | n/a | ok |
| 128 | 14.471 | 8845.0 | n/a | ok |

- 环境：Windows 10.0.26300 x64；PyTorch 2.15.0+cpu；seed=303；2026-12-14；
  CPU 本机 x64（型号未采集；读数仅作示例）；CPU 无 VRAM，`peak_mem_mb` 只能是 `n/a`。
- 读法：step 时间 7.4→8.0→14.5 ms，吞吐 1078→3998→8845；
  吞吐随 batch 明显上升，不能再说“变化不大”。

### 4.2 CPU profile（5 步）

- `aten::mm` 32.15%
- `aten::addmm` 17.27%
- `Optimizer.step#Adam.step` 6.45%
- `aten::sigmoid` 2.34%（第 10）
- `BCEWithLogitsLoss` 未进 top 10

op 名随 PyTorch 版本/实现变；正文按这组读数写，不再写“预期 top 是
linear/BCE”。

### 4.3 其他

- `grad-accum`：直接比较 `.grad`，只取一个有效 batch（32 条），`--samples 256` 只用于生成/校验数据；判据 `< 1e-4`；书中复跑 `grad_max_abs_diff=1.583e-08`，PASS。环境同 §4.1（Windows 10.0.26300 x64、PyTorch 2.15.0+cpu、seed=303、2026-12-14）。
- GPU 读数由调度方 2026-12-23 在 Linux + H20-3e GPU0（PyTorch 2.15.0+cu132，单次，共享卡）复跑：
  - `device-report`：`device 0: NVIDIA H20-3e`, `total memory: 143426 MB`, `capability: 9.0`；
  - `bench --device cuda --batch-sizes 8,32,128 --steps 20`：`step_ms` 1.367 / 2.883 / 1.040，`samples_per_s` 5852.6 / 11099.8 / 123059.6，`peak_mem_mb` 65.1 / 65.2 / 66.3（抖动大，仅环境参考，不写跨卡加速比）；
  - `vram-budget --measure`：batch 8 `max_memory_allocated=48.6 MB`（估算 38.2 MB，差 +10.3 MB）；
  - `amp-compare --batch-size 128`：FP32 2.721 ms / 66.3 MB / loss 0.6990；AMP 2.960 ms / 65.6 MB / loss 0.6990；
  - `oom --cap-mb 512`：捕获 OOM 后修复 PASS（micro_batch=64, accum=4, amp=True, loss=0.6920, peak=63.2 MB）；
  - `profile --device cuda --steps 5`：CUDA 列以 `Optimizer.step#Adam.step`、`aten::mm`/`aten::addmm` 与 GEMM kernel 为主。

## 5. 字号与图

- 图 1：CPU/GPU 分工示意，不画假 benchmark。
- 图 2：四笔主账 + 临时开销的堆叠条形，标“估算”。
- 图 3：batch vs step time / samples/s；本机 CPU 三个实测点
  （8/32/128），512 只保留刻度；GPU 点待有 CSV 再画。
- 图 4：AMP + 梯度累积流程，横向。
- 图 5：OOM 排查决策树（Mermaid），`{mermaid}` + flowchart-v2 视觉核对。

## 6. 未验证项

- 其他 GPU 型号/平台/云环境未验证；本次仅 Linux + H20-3e GPU0 单次实测（共享卡，读数有抖动，不写跨卡加速比）。
- `set_per_process_memory_fraction` 在 Colab/不同 CUDA 版本的行为未验证；
  若不可用，脚本跳过 OOM 触发、不做不受限分配，但仍跑修复分支。
- `torch.profiler` 表列名随版本略有差异；代码对 `self_cuda_time_total`
  做了 CPU 回退。
- CPU 步时与机器相关；不要跨机器比较。
