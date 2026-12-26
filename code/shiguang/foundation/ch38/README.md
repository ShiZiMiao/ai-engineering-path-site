# 第 38 章：PyTorch 入门

本目录是《AI 工程之路》第 38 章的示例代码。它把第 37 章手写的
NumPy 反向传播换成 PyTorch：张量、autograd、Dataset/DataLoader、五步训练
循环、`train()`/`eval()`、`state_dict` 保存/加载。主线只用 CPU；`--device`
默认 `cpu`，GPU 分支保留代码与说明，但未在本机验证。

## 文件

- `data.py`：XOR 四点；两月牙 300 点；按类别分层切分 train/val；
- `dataset.py`：`PointDataset(Dataset)`、`make_datasets`、`make_loaders`；
- `model.py`：`MLP(nn.Module)`，输出 logits；`count_parameters`；
- `reference.py`：第 37 章的解析前向/反向，供 `autograd-check` 对照；
- `train.py`：`set_seed`、`resolve_device`、`train_one_epoch`、`evaluate`、
  `fit`、`predict_proba`、`save_checkpoint`、`load_checkpoint`；
- `main.py`：命令行入口（见下）；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：数据、Dataset/DataLoader、autograd、训练/验证、保存/加载、练习 skip；
- `make_figures.py`：5 组 light/dark SVG，写到 `book/assets/images/ch38/`；
- `DATA_NOTES.md`：数据口径、seed、切分与边界；
- `CHECKLIST.md`、`review-record.md`：工程门与审查记录。

## 数据口径

- XOR：`(0,0)->0`、`(0,1)->1`、`(1,0)->1`、`(1,1)->0`，4 行 × 2 列；
  只做机制检验，没有验证/测试集；
- 两月牙：300 个点，两类各 150，`seed=411`、`noise=0.10`；按类别分层切
  240/60（train 120+120，val 30+30），切分 `seed=7`；
- 两者都是数学玩具，不是拾光集市平台数据，不含个人信息；不写入
  `docs/case-shiguang.md`。键盘样本绑定第 27–30 章，本章不引入。

## 安装（PowerShell，从本目录开始）

先装 PyTorch 官方 CPU wheel（避免默认包拉 CUDA，下载数百 MB）：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "torch==2.15.0+cpu" --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`README`/`requirements.txt` 锁 `torch 2.15.0+cpu`（本机实测）；安装命令以
<https://pytorch.org/get-started/locally/> 的 selector 为准；网络慢时预留
下载时间。

## 命令与预期

### `python main.py tensor-report`

打印 XOR 张量的 shape/dtype/device、reshape/索引/广播，以及
`torch.from_numpy` 的共享内存现象。预期：`X` 为 `(4, 2)`、`float32`；
`from_numpy` 的 `shares_memory=True`，`torch.tensor` 的为 `False`。

### `python main.py batches --data moons --batch-size 32`

预期：

```text
data: moons  train=240  batch_size=32
train batches=8  first=(32, 2)  last=(16, 2)
epoch = 8 iterations
val=60  batches=2  first=(32, 2)  last=(28, 2)
```

### `python main.py train --data xor --epochs 4000`

预期：XOR 4/4、`train_eval_loss`（XOR 无验证集，训练集回读）`< 0.01`，退出码 0；默认 `hidden=8`、`lr=0.5`、
`seed=7`、`epochs=4000`。本机复跑（seed=7、4000 epochs）：loss 0.0069、
accuracy 1.000。`--epochs 3000` 在本机仍为 4/4，但 loss 0.0114、FAIL；4000
才 0.0069、PASS。不要用 Adam 兜底（第 41 章才讲）。

### `python main.py train --data moons --epochs 800 --lr 1.0 --hidden 8`

预期：val accuracy `>= 0.85`（CI smoke）；本机复跑（seed=7、800 epochs）：
val_loss 0.0046、val_acc 1.000。两月牙不达标时先调 `--lr`/`--epochs`/
`--hidden`，不要改数据或加优化器。

### `python main.py autograd-check`

默认单点 `x=(0,1), y=1`，把 2-2-1 的 autograd 梯度与第 37 章手推逐项比较
（`nn.Linear` 权重转置后比较）。本机复跑：`loss=0.300999`，W1/b1/W2/b2
四项 max relative error 均为 `0.00e+00`（PASS，判据 `< 1e-6`）。
`--all` 用四点平均。

### `python main.py save-load`

训练一个 XOR 小模型（默认 4000 epochs，训练到 4/4 后保存；未到 4/4 会退出且不写 checkpoint），保存 `state_dict` 到 `artifacts/xor_state.pt`，
装进新模型后比较预测；再保存含 optimizer/epoch/config/seed 的
`artifacts/xor_checkpoint.pt`，加载前后各 `evaluate` 一次并续训 1 epoch。
本机复跑：`max_abs_diff=0.00e+00`；checkpoint 的 epoch/config 能读回。
若沿用旧的 `--epochs 500` checkpoint，模型只到 2/4，需重新生成后再做四点预测。

### `python main.py predict --checkpoint artifacts/xor_checkpoint.pt`

加载 `save-load` 生成的 checkpoint，打印 XOR 四点的 logits/prob/pred；
也可以用 `--x 0 1` 做单点预测。模型结构（`--hidden`）要与保存时一致。

### `python main.py mode-demo`

只演示开关，不教 Dropout 原理：

```text
train mode: two forwards max_abs_diff=0.170641
eval mode:  two forwards max_abs_diff=0.000000
eval + backward: x.grad is not None = True
no_grad: out.requires_grad = False
PASS: train 模式有随机性，eval 模式固定；eval 不关梯度
```

## 失败对照

- 漏 `optimizer.zero_grad()`：梯度累加，loss 会异常/震荡；用
  `practice.py` 的 `train_one_epoch_todo` 或临时删掉 `zero_grad()` 复现；
- 漏 `model.eval()`：`mode-demo` 的临时 Dropout 模型在 train 模式预测不稳定；
- device 不一致：有 GPU 时把模型放 `cuda`、数据留 `cpu`，会报
  `Expected all tensors to be on the same device`；作者在 Linux + H20-3e GPU0 用
  `python device_mismatch_demo.py` 复现：`model_device=cuda:0 x_device=cpu` →
  `Expected all tensors to be on the same device ... mat1 is on cpu ... cuda:0`；
  其他环境未验证；
- 标签 dtype：`BCEWithLogitsLoss` 的 target 要 float；用 `long` 会报错。

## 工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
python -m pytest -q
python main.py train --data xor --epochs 4000
python main.py autograd-check
python main.py save-load
```

`pytest` 默认会跳过 `tests/test_practice.py` 的练习测试；做完一个 TODO，就去掉对应测试的 skip 再跑。`train`/`autograd-check`/`save-load` 失败时以退出码 1 结束，CI 能据退出码拦截。

## 官方文档

- PyTorch 文档：<https://pytorch.org/docs/stable/>
- 安装 selector：<https://pytorch.org/get-started/locally/>
- 数据：<https://pytorch.org/docs/stable/data.html>
- `nn`：<https://pytorch.org/docs/stable/nn.html>
- `optim`：<https://pytorch.org/docs/stable/optim.html>
- `BCEWithLogitsLoss`：<https://pytorch.org/docs/stable/generated/torch.nn.BCEWithLogitsLoss.html>

写作时主流做法是 PyTorch 2.x + `state_dict` + `BCEWithLogitsLoss`；请查最新
文档确认版本与安装命令。

## 图

`python make_figures.py` 会写 5 组 light/dark SVG 到
`book/assets/images/ch38/`：

- `fig-02-1-numpy-to-torch`：第 37 章手写 vs PyTorch 对照；
- `fig-02-2-autograd-graph`：计算图与前向/反向；
- `fig-02-3-data-pipeline`：300 → 240/60 → 8/2 批；
- `fig-02-4-training-loop`：五步循环、train/eval、checkpoint；
- `fig-02-5-train-val-curve`：两月牙 train/val 曲线（实跑）。

5 组图由 `make_figures.py` 生成；图 5 为两月牙实跑曲线（train 0.0114、
val 0.0046、val_acc 1.000，seed=7、800 epochs）。读数同时写进
`DATA_NOTES.md`/`review-record.md`，不提交 `artifacts/`。
