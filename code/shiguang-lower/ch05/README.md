# 第 5 章：正则化、优化器与泛化

本目录是《AI 工程之路》基础·下第四部第 5 章的示例代码。它用一套小样本、
带标签噪声的合成二分类数据，把“train 降、val 不降”之后的训练配方拆成
可对比的几件事：weight decay、Dropout、early stopping、BN/LN/RMSNorm、
激活、优化器、学习率调度、梯度裁剪与消融。主线 **CPU-only**，不需要
GPU、API key 或联网。

## 文件

- `data.py`：小样本合成数据（两月牙 + 噪声维 + 标签翻转）；分层切分；
  标准化（train 统计量复用到 val）。
- `model.py`：`RecipeMLP`，可换 `norm`（none/bn/ln/rms）、`activation`
  （relu/sigmoid/tanh）与 `dropout`；块顺序 Linear → Norm → Activation → Dropout。
- `norm.py`：手写 LayerNorm/RMSNorm，并与 PyTorch 对照。
- `optim.py`：SGD/momentum/Adam/AdamW 的参数组；constant/cosine/
  warmup-cosine 调度。
- `train.py`：`TrainConfig`、五步循环、早停/restore best、梯度裁剪、
  train/val/gap 历史。
- `ablation.py`：8 个配置 × 多 seed 的消融与 mean/std 汇总。
- `main.py`：命令行入口（见下）。
- `practice.py`：必做 TODO 1–6 + L3 TODO 7–8。
- `tests/`：数据、模型、归一化、优化器、训练、消融、练习 skip。
- `make_figures.py`：图 5.1–5.3 的 light/dark SVG 生成器；图 5.4 是正文
  Mermaid，不在此脚本。
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

`requirements.txt` 是唯一安装入口，已固定 CPU wheel 与依赖版本（`--extra-index-url`
指向 PyTorch 官方 CPU 索引；`pyproject.toml` 不重复声明 torch）：

```powershell
python -m pip install -r requirements.txt
```

换机器/版本时按 <https://pytorch.org/get-started/locally/> 的官方 selector
核对 CPU wheel；`2.15.0+cpu` 是本章写作时的版本，不是所有读者的固定要求。

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

运行时不联网；没有 API key。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang-lower/ch05/`）下执行；读数为主编/
> 试读本机复跑（Windows，Python 3.12.10，PyTorch 2.15.0+cpu，seed=505）。
> `ablation` 默认使用 `seeds=0,1,2`，不使用通用 `--seed`。

### `python main.py baseline --seed 505`

```text
train=0.0001  val=3.4870  gap=+3.4869  val_acc=0.672
best_epoch=2  stopped_epoch=120  restored=False  status=ok
# 还会打印 steps_to_target / max_grad_norm / clipped_steps / post_clip_grad
# 以及 bn_mean_abs / bn_var_mean / dead_unit_ratio
```

`baseline` 使用小样本 + 标签噪声，train loss 很快贴近 0、val loss 在
best epoch 2 之后回升；这是极端过拟合的构造示例，不代表模型好坏。

### `python main.py regularize --method wd --wd 0.01`

```text
train=0.0452  val=1.0764  gap=+1.0311
```

另有：

```powershell
python main.py regularize --method dropout --p 0.3
python main.py regularize --method early --patience 15
```

`early` 只在 val 上选 best，并 `restore` 最佳 `state_dict`；本机
`train=0.5430  val=0.5144  gap=-0.0286  best_epoch=2  stopped_epoch=17`。

### `python main.py norm --kind bn --batch-size 64`

归一化对比：`--kind none|bn|ln|rms`。BN 的 batch size 可改小观察统计量
波动；`_print_result` 会打印 `bn_mean_abs`/`bn_var_mean`；batch=1 在训练
模式会报错，这是 BN 的边界。本机 `bn` 为 `train=0.0002  val=2.6799`。

### `python main.py activation --kind relu`

激活对比：`--kind relu|sigmoid|tanh`。同一数据/初始化/lr 下比较收敛与
grad norm；`_print_result` 会打印 `dead_unit_ratio`（ReLU 隐藏层输出 ≤0
的比例；非 ReLU 为 nan）。不宣称某一种永远更好。

### `python main.py optimizer --kind adam --wd 0.01` / `--kind adamw --wd 0.01`

优化器对比：`--kind sgd|momentum|adam|adamw`。`--wd 0` 时 Adam 与 AdamW
的更新相同；要看解耦 weight decay 的差别，必须给非零 `--wd`。本机
80 epochs、3 seeds 的消融均值：Adam+wd=0.01 为 `train=0.0491 val=1.1009
gap=1.0518`；AdamW+wd=0.01 为 `train=0.0002 val=3.2012 gap=3.2010`。
`momentum` 未单独复跑，保留为选做。

### `python main.py schedule --kind warmup-cosine`

调度对比：`--kind constant|cosine|warmup-cosine`。调度按 optimizer step
计；打印首/中/末学习率。本机 `lr@1=1.0417e-03`、`lr@120=0.0000e+00`。

### `python main.py clip --max-norm 1.0 --lr 1.0`

同一高 lr 下比较不开/开梯度裁剪；打印 pre-clip/max/post-clip grad norm 与
`clipped_steps`。本机 no-clip `train=0.6125 val=0.7950`，clip `train=0.6862
val=0.7051`。裁剪是限速器，不是 lr 的替代。

### `python main.py ablation --seeds 0,1,2 --csv artifacts/chl05_ablation.csv`

8 个配置 × 3 seeds；终端输出汇总
`config,train_mean,train_std,val_mean,val_std,gap_mean,gap_std,acc_mean,acc_std,best_epoch_mean,stopped_epoch_mean`，
CSV 写逐 seed 原始行（列名与终端不同）。消融固定数据/切分/预算，只改一个
因素；`wd` 行是 Adam+wd=0.01，`adamw` 行是 AdamW+wd=0.01，比较优化器时
只比这两行。终端按 4 位小数输出，表 5.6 同口径；精确值见 CSV。mean±std 是 seed 波动，不是置信区间。

### `python main.py smoke`

小数据 1 epoch 的软件 smoke test：loss 有限、参数确实变化。不是模型评测。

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

`data.py` 的特征和标签是运行时生成的**合成教学数据**，不是拾光集市平台
数据，也不对应真实字段；不写入 `docs/case-shiguang.md`，不新增案例圣经
§6.x。seed、形状、标签噪声见 `DATA_NOTES.md`；`artifacts/` 不进 Git。

## 时效

本章原理层（泛化差距、weight decay/Dropout/早停、BN/LN/RMSNorm 的统计
维度、SGD/Adam/AdamW、warmup/cosine、裁剪、消融逻辑）可长期使用；工具层
（PyTorch optim/scheduler/norm/dropout/clip API、`nn.RMSNorm` 可用性、
默认超参）会变。写作时主流做法是 PyTorch 2.x + CPU 小模型；请查官方
文档当前版本。
