# 第 4 章：训练调试

本目录是《AI 工程之路》基础·下第四部第 4 章的示例代码。它用 8 维合成
二分类数据、一个小 MLP 和一套故障注入，把“loss 不降”拆成可观察症状、
三个探针和可复跑的记录。主线 **CPU-only**，不需要 GPU、API key 或联网。

## 文件

- `data.py`：8 维合成数据（前 2 维两月牙 + 6 维噪声）；train/val 切分；
  标准化（train 统计量复用到 val）；NaN/标签错位注入。
- `model.py`：`DebugMLP`（Sigmoid 隐藏层，默认 8→32→32→1）与
  `LinearModel`（容量不足对照）；`zero_init`。
- `train.py`：`TrainConfig`、seed、五步循环、故障注入、逐层梯度/参数 delta、
  读数分类。
- `probes.py`：初始 loss、单批过拟合、lr/激活/梯度探针。
- `bugs.py`：十种故障的注册表（§2 表与 §6 atlas 共用）。
- `repro.py`：config 快照、同 seed 复跑、smoke test。
- `main.py`：命令行入口（见下）。
- `practice.py`：必做 TODO 1–5 + L3 TODO 6–8。
- `tests/`：数据、模型、训练、探针、复现、练习 skip。
- `make_figures.py`：图 1/2/4 的 light/dark SVG 生成器；图 3 是正文
  Mermaid，不在此脚本。
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

先装 PyTorch CPU 版。写作时本机用：

```powershell
python -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
```

换机器/版本时按 <https://pytorch.org/get-started/locally/> 的官方 selector
复制命令，不要从旧博客抄索引地址；`2.15.0+cpu` 只是本机示例，不是所有
读者的固定要求。

再装本章依赖：

```powershell
python -m pip install -r requirements.txt
```

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` 不锁 `+cpu` 构建变体；运行时不联网；没有 API key。

## 命令与预期输出

### `python main.py baseline --seed 404`

打印 config、环境行、周期性 train/val loss 和最终读数：

```text
final_train=0.0113  final_val=0.0223  val_acc=0.990
status=ok
wrote: artifacts/chl04_config.json
```

final 读数为主编本机复跑（Windows，PyTorch 2.15.0+cpu，seed=404）；
`initial_loss` 改用 0/1 各半 batch，旧的 `0.7977` 来自单类 batch，已作废，
用 `init-loss` 重新看 `batch_label_mean` 与 gap。`status` 只是教学标签。

### `python main.py init-loss --seed 404`

打印初始 loss、随机基线（平衡二分类约 `ln2`）、gap、标签均值、输入
mean/std/min/max、NaN/Inf 计数和参数量。初始 loss 是参考线，不是模型质量。

### `python main.py overfit-batch --batch-size 16 --steps 200`

固定 16 条训练样本（0/1 各半）跑 200 步，打印每 20 步的 loss，最后给 PASS/FAIL。
本机 batch=16：healthy PASS、misalign FAIL；PASS 只说明这几条能背下来，不代表泛化。
可加 `--bug misalign` 等对照。

### `python main.py lr-probe --lrs 1e-4,1e-3,1e-2,1e-1,1 --csv artifacts/chl04_lr_probe.csv`

同 init、同数据短跑五档 lr，打印 `lr,first_loss,last_loss,grad_norm,param_delta_max`。
只判断数量级是否离谱，不选最优 lr；本章五档里 `1.0` 最低，按 CSV 读。

### `python main.py activation-report --bug zero-init`

一个 batch 的首层激活 mean/std、逐层 grad norm 与逐层 param delta；
用于对照 `--bug none` 和 `--bug partial-optimizer`。

### `python main.py symptom --bug lr-high`

单条故障一行；`python main.py symptom --all --csv artifacts/chl04_symptoms.csv`
跑十种故障，列：

```text
bug,layer,first_loss,min_loss,final_loss,val_acc,grad_norm,param_delta_min,param_delta_max,finite,status
```

atlas 用短跑配置（默认 512 条、60 epochs），不要和完整 baseline 的末值直接比。

### `python main.py repro --seed 404 --epochs 20`

同 seed 跑两次，比较 initial/final loss；默认容差 `1e-6`。同 seed 只控制
随机源，BLAS/线程/GPU 仍可能带来差异。

### `python main.py smoke`

小数据 1 epoch 的软件 smoke test：loss/val 有限、参数确实变化。不是模型评测。

## 测试与工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
python -m pytest -q
```

`tests/test_practice.py` 默认全部 skip；做完一个 TODO 就删对应 skip。
本章没有 GPU 分支；所有命令 CPU 可跑。

## 数据边界

`data.py` 的 8 维特征和标签是运行时生成的**合成教学数据**，不是拾光集市
平台数据，也不对应真实字段；不写入 `docs/case-shiguang.md`，不新增案例
圣经 §6.x。seed、形状、用途见 `DATA_NOTES.md`；`artifacts/` 不进 Git。

## 时效

本章原理层（症状分类、排查顺序、三个探针、复现清单）可长期使用；工具层
（PyTorch randomness 相关 API、pytest、`json`/`dataclasses`）会变。写作时
主流做法是 PyTorch 2.x + pytest + 标准库；请查官方文档当前版本。
