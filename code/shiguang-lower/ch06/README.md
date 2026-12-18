# 第 6 章：CNN 与视觉任务

本目录是《AI 工程之路》基础·下第四部第 6 章的示例代码。它用一套运行时
生成的 32×32 合成商品图（键盘/耳机/锅具三分类），把卷积、池化、感受野、
小 CNN 训练与数据增强拆成可运行、可对照的几件事。主线 **CPU-only**，不
需要 GPU、API key 或联网。

## 文件

- `data.py`：合成图像生成、分层切分、`ImageDataset`、`make_loaders`；
- `augment.py`：纯 tensor 的 flip/crop/brightness/contrast，只在 train 生效；
- `model.py`：`FlattenMLP`、`SmallCNN`、参数量统计、逐层形状；
- `ops.py`：`conv_output_size`、手写 `manual_conv2d`/`manual_max_pool2d`、
  感受野递推；
- `train.py`：`TrainConfig`、五步循环、验证/混淆矩阵、best-val 恢复；
- `main.py`：命令行入口（见下）；
- `practice.py`：必做 TODO 1–6 + L3 TODO 7–8；
- `tests/`：数据、增强、模型、算子、训练、练习 skip；
- `make_figures.py`：图 6.1–6.3 的 light/dark SVG 生成器；图 6.4 是正文
  Mermaid，不在此脚本；
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements.txt` 是唯一安装入口，已固定 CPU wheel 与依赖版本（`--extra-index-url`
指向 PyTorch 官方 CPU 索引；`pyproject.toml` 不重复声明 torch）。换机器/版本时
按 <https://pytorch.org/get-started/locally/> 的官方 selector 核对 CPU wheel；
`2.15.0+cpu` 是本章写作时的版本，不是所有读者的固定要求。

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

运行时不联网；没有 API key；不依赖 torchvision/PIL。真实图片读取与
`torchvision.transforms` 属于工具层，正文只给链接。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang-lower/ch06/`）下执行；训练读数受
> 机器/BLAS/版本影响，换机器要重新记录。形状/参数量是确定的；训练
> accuracy 由本机复跑回填，不在 README 里编造。

### `python main.py shapes`

```text
input shape=(2, 3, 32, 32)
     features.0  shape=(2, 8, 32, 32)  params=224
     features.1  shape=(2, 8, 32, 32)  params=16
     features.2  shape=(2, 8, 32, 32)  params=0
     features.3  shape=(2, 8, 16, 16)  params=0
     features.4  shape=(2, 16, 16, 16)  params=1168
     features.5  shape=(2, 16, 16, 16)  params=32
     features.6  shape=(2, 16, 16, 16)  params=0
     features.7  shape=(2, 16, 8, 8)  params=0
     features.8  shape=(2, 32, 8, 8)  params=4640
     features.9  shape=(2, 32, 8, 8)  params=64
    features.10  shape=(2, 32, 8, 8)  params=0
    features.11  shape=(2, 32, 1, 1)  params=0
           head  shape=(2, 3)  params=99
total_params=6243
mlp_params=196867
data=classes=3 names=keyboard,headphones,cookware image=32x32x3 split=360/270/270 synthetic=true
receptive_fields=[3, 4, 8, 10, 18] gap_rf=46 clipped=32
```

### `python main.py baseline --model mlp --seed 606`

打印 `params`、`train_loss/train_acc`、`val_loss/val_acc`、`best_epoch`。
MLP 参数量为 `196867`；默认配置复核 train=0.464、val=0.519、best_epoch=11。

### `python main.py baseline --model cnn --seed 606`

CNN 参数量为 `6243`；默认配置复核 train=0.967、val=0.967、best_epoch=8。与 MLP 使用同一数据/预算，只换模型。不要把一次运行的结果写成“CNN 永远更好”。

### `python main.py train --model cnn --augment basic --seed 606 --test`

训练 CNN + basic 增强；`--test` 只在最终模型上读一次测试集，并打印
`test_loss/test_acc/test_per_class/test_confusion`。本次复核 test loss=0.3255、
acc=0.989、per-class=`[0.9778, 1.0, 0.9889]`、混淆矩阵=`[[88,0,2],[0,90,0],[0,1,89]]`。
不加 `--test` 时不碰测试集。

### `python main.py compare --augs none,basic,strong --seeds 0,1,2 --csv artifacts/chl06_aug.csv`

固定 `data_seed/split_seed`，只变增强强度与 seed；终端打印
`augment,val_acc_mean,val_acc_std,val_loss_mean,val_loss_std,train_acc_mean,best_epoch_mean`，
CSV 写逐次运行原始行。mean±std 是 3 个 seed 的描述统计，不是置信区间。
当前默认配置复核：none `0.9210±0.0778`、basic `0.9173±0.0493`、
strong `0.9074±0.0676`；差异在 seed 波动内，strong 更差。

### `python main.py smoke`

小数据 1 epoch 的软件 smoke test：loss 有限、accuracy 在 `[0,1]`，打印
`smoke_train=... smoke_val=... smoke_val_acc=... PASS`。不是模型评测。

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

`data.py` 的图像是运行时生成的**合成教学数据**，不是拾光集市平台数据，
不是真实商品照片，也不对应真实拍摄条件；不写入 `docs/case-shiguang.md`，
不建数据卡/模型卡。生成参数、seed、切分与读数见 `DATA_NOTES.md`；
`artifacts/` 不进 Git。P3 的数据集、标注一致性与成本曲线在第 20 章。

## 时效

本章原理层（卷积/池化/感受野/权重共享/数据增强/视觉任务地图）可长期
使用；工具层（PyTorch `Conv2d`/池化/`BatchNorm2d`/`CrossEntropyLoss`/
`DataLoader`，torchvision transforms/models）会变。写作时主流做法是
PyTorch 2.x + CPU 小模型；请查官方文档当前版本。
