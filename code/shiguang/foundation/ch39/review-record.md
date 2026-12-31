# 第 3 章代码审查记录（GPU 与显存基础）

## 意图

用一个小型 MLP（约 2.1M 参数）和 64 维合成特征，把 GPU/显存这条线
做成可复跑的闭环：设备信息、四笔账估算、CPU/GPU × batch 吞吐、AMP、
梯度累积、OOM 排查与 profiling。主线 CPU 可跑；GPU 分支由调度方
2026-12-23 在 Linux + H20-3e GPU0（PyTorch 2.15.0+cu132，单次，共享卡）
实跑；其他显卡/平台未验证，不写跨卡加速比。

## 改动

- 新增 `code/shiguang/foundation/ch39/`：
  - `data.py`：64 维合成审核特征；`seed=303`；`split_data` 切分；
  - `model.py`：`AuditMLP`（`in_dim=64`、`hidden=1024`、`depth=3`），
    无 BN/Dropout；默认 2,166,785 参数；
  - `vram.py`：参数/梯度/优化器状态/激活值/临时开销估算；
  - `train.py`：`resolve_device`、AMP 训练步、梯度累积、benchmark、
    `torch.profiler`；
  - `main.py`：`device-report`/`vram-budget`/`bench`/`amp-compare`/
    `grad-accum`/`oom`/`profile`；
  - `practice.py`：5 个必做 TODO + 3 个 L3 TODO；
  - `tests/`：数据、模型、四笔账、累积等价、benchmark smoke、练习 skip；
  - `make_figures.py`：4 组 light/dark SVG 生成器；图 3 读取实测 CSV，无 CSV 用主编 CPU 读数 fallback；
  - `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`requirements.txt`、
    `pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-lower/03-gpu-vram-basics.qmd`。
- 新增 `book/assets/images/ch39/` 下 4 组 8 个 SVG；图 3 为本机 CPU 三点（8/32/128），512 无点；GPU 点未画图，只在正文/记录给读数。
- 同步 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、`STYLE.md`；
  新增 `.github/workflows/ch39.yml`；已进入 `_quarto-publish.yml` 与
  `code/shiguang/foundation/published.txt`（线上已发布）。

## 我跑了什么

- **写作会话未执行 Python、pytest、ruff、Quarto 或 CI**（沙箱限制）。
- 预计本机复跑命令：
  - `python main.py device-report`
  - `python main.py vram-budget --batch-sizes 8,128,512`
  - `python main.py bench --device cpu --batch-sizes 8,32,128 --steps 20`
  - `python main.py grad-accum --micro-batch 8 --accum 4 --samples 256`
  - `python main.py profile --device cpu --steps 5`
  - `ruff check .`、`ruff format --check .`、`python -m compileall -q .`、
    `python -m pytest -q`
- CPU `bench`/`profile` 已用书中复跑读数回填；`grad-accum` 书中复跑 `1.583e-08`，PASS；正文/README 直接比较 `.grad`。
- 调度方 2026-12-23 复跑：Linux + H20-3e GPU0 上执行 `device-report`、`bench --device cuda`、`vram-budget --measure`、`amp-compare`、`oom --cap-mb 512`、`profile --device cuda`；结果见正文 §39.7 与 `DATA_NOTES.md` §4.3。其他显卡/平台未验证。

## 我查了什么（静态核对）

- 参数：`64×1024+1024 = 66,560`；`1024×1024+1024 = 1,049,600` ×2；
  `1024×1+1 = 1,025`；合计 `2,166,785`。
- 四笔账：FP32 下 params/grads 各 `2,166,785×4 ≈ 8.27 MB`；Adam
  优化器状态 `2× ≈ 16.53 MB`；激活值 `batch×1024×3×4×2`；overhead 15%。
  表值与公式一致。
- 梯度累积：`loss/accum_steps` 后 backward；每 K 个微批 `step/zero_grad`；
  `batch=8×4` 与 `batch=32` 在无 BN/Dropout 的 MLP 上应一致；判据
  `<1e-4`。
- AMP：`torch.amp.autocast("cuda", dtype=torch.float16)` +
  `torch.amp.GradScaler("cuda")`；只在 CUDA 启用；参数/梯度/优化器状态
  仍 FP32，激活值/部分计算走低精度。
- OOM：`set_per_process_memory_fraction` 在分配模型前调用；只在 CUDA；
  CPU skip；捕获 `torch.cuda.OutOfMemoryError`；不实际吃满整卡。
- 计时：warmup + 重复 + 中位数；GPU 计时前后 `synchronize()`；
  `samples/s = batch / step_s`。
- profiler：CPU `self_cpu_time_total`；GPU `self_cuda_time_total`，
  失败回退 CPU 列。
- 路径：正文 `book/foundation-lower/03-gpu-vram-basics.qmd`；图片
  `../assets/images/ch39/`；代码 `code/shiguang/foundation/ch39/`；未写到
  其他册/章。

## 发现与修正

- `cmd_bench`/`cmd_amp_compare` 在每次新建模型前补 `set_seed(args.seed)`，保证 batch/AMP 对比的初始化一致。
- `backward_loss` 改为返回 detached Tensor，`train_step` 不再每个微批 `.item()`；benchmark 只在计时结束后取一次，梯度累积在整轮结束时取一次。
- `grad-accum` 改为 `accumulated_gradients` 直接比较 `.grad`，不再比较训练后的参数；输出字段改为 `grad_max_abs_diff`。
- `cmd_bench` CSV 改为 7 列（去掉 `loss`），与 stdout、README、正文一致。
- `cmd_oom` 在 API 不可用时跳过触发，不做不受限分配；修复分支检查 loss 有限、峰值不超过 cap，才打印 PASS。
- `format_bytes` 在 `main.py` 未使用，已删 import，避免 ruff F401。
- `profile_config` 的 `table(sort_by=...)` 增加 `AttributeError` 回退，兼容不同 PyTorch 版本的列名。
- 正文不写“AMP 显存减半”；改为“省激活值/部分计算，参数/梯度/
  优化器状态通常仍是 FP32，按四笔主账分别估算”。
- 正文不引用附录五；只回链基础上第 1 章 §5。

## 残余风险

- 其他 GPU/平台未验证：AMP/OOM/GPU 对比只在 H20-3e GPU0 单次跑过；首次换卡运行可能
  需要调 `cap_mb`、`oom_batch` 或 profiler 列名（本次 `oom --cap-mb 512` 已 PASS）。
- `set_per_process_memory_fraction` 在 Colab/不同 CUDA 版本的行为未验证。
- CPU bench/profile 使用书中复跑读数；`grad-accum` 复跑 `1.583e-08`，PASS。
- 图 3 已画 CPU 三点（8/32/128）；GPU 点未画图，只在正文/记录给读数，512 无点。
- `ch39.yml` 已通过（7d622fb，2026-12-22）；GPU 测试在 CI 中 skip。
- `torch 2.15.0` 的 AMP/profiler API 以官方文档为准；旧 `torch.cuda.amp`
  只作兼容说明。
