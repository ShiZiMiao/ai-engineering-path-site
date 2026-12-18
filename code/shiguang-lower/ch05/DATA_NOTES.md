# 第 5 章数据与读数记录

## 1. 合成数据

- 名称：小样本 + 标签噪声的合成二分类（教学构造）。
- 生成：`data.make_recipe_data(n_samples=512, in_dim=16, noise=0.15,
  label_noise=0.12, seed=505)`。
- 形状：`x (n, 16)`、`y (n, 1)`；`float32`；标签 0/1。
- 前 2 维：两月牙；其余 14 维：`N(0, 0.5)` 噪声。
- 标签翻转：默认 12% 的标签在生成后翻转，用来制造可读的 train/val gap；翻转后类别数约为 261/251，train 为 131/125，属于**近似平衡**。
- 切分：`split_data(..., val_ratio=0.5, seed=17)` 分层切分，默认 256/256。
- 标准化：基线用 **train 的均值/标准差**，val 复用 train 统计量。
- 边界：**不是拾光集市平台数据，不对应真实字段**；不写入
  `docs/case-shiguang.md`，不新增案例圣经 §6.x；只用于训练配方读数，
  不写模型能力结论。

## 2. 模型与基线

- `RecipeMLP(in_dim=16, hidden=64, depth=2)`：16→64→64→1；默认 ReLU、
  无归一化、无 Dropout；输出 1 个 logit。
- 优化器：Adam，默认 `lr=0.01`、`weight_decay=0.0`；120 epochs，
  batch 64，constant lr。
- 损失：`BCEWithLogitsLoss`。
- 参数量：由 `count_parameters` 打印；正文不把参数量当验收线。

## 3. 读数记录（主编/试读本机复跑）

环境：Windows，Python 3.12.10，PyTorch 2.15.0+cpu，seed=505（`ablation`
用 seeds 0/1/2）。以下为已实际跑出的读数；没有复跑的项明确标“未单独复跑”。

| 命令 | 关键读数 |
|---|---|
| `baseline --seed 505` | `train=0.0001 val=3.4870 gap=+3.4869 val_acc=0.672 best_epoch=2 stopped_epoch=120 restored=False` |
| `regularize --method wd --wd 0.01` | `train=0.0452 val=1.0764 gap=+1.0311` |
| `regularize --method dropout --p 0.3` | `train=0.0501 val=2.1731 gap=+2.1230` |
| `regularize --method early --patience 15` | `train=0.5430 val=0.5144 gap=-0.0286 best_epoch=2 stopped_epoch=17 restored=True` |
| `norm --kind bn --batch-size 64` | `train=0.0002 val=2.6799 gap=+2.6797`；`bn_mean_abs`/`bn_var_mean` 见命令输出 |
| `norm --kind ln` | 80 epochs 消融均值：`train=0.000075 val=2.676 gap=2.676` |
| `norm --kind rms` | 未单独复跑；按命令输出读 |
| `activation --kind relu/sigmoid/tanh` | 未单独复跑；正文不写死三档数值，命令输出 `dead_unit_ratio` |
| `optimizer --kind adam/adamw --wd 0.01` | 80 epochs、3 seeds 消融均值：Adam+wd `train=0.0491 val=1.1009 gap=1.0518`；AdamW+wd `train=0.00019 val=3.2012 gap=3.2010` |
| `optimizer --kind sgd/momentum` | `sgd: train=0.6277 val=0.6305`；`momentum` 未单独复跑 |
| `schedule --kind warmup-cosine` | `lr@1=1.0417e-03`、`lr@120=0.0000e+00` |
| `clip --max-norm 1.0 --lr 1.0` | no-clip `train=0.6125 val=0.7950`；clip `train=0.6862 val=0.7051`；pre-clip 前几轮 >100，最后约 0.026 |
| `smoke` | `smoke_train=0.7306 smoke_val=0.7095 param_delta_max=2.0013e-02 PASS` |
| `ablation --seeds 0,1,2` | 8 配置 × 3 seeds；汇总见正文表 5.6，逐行见 `artifacts/chl05_ablation.csv` |

- `artifacts/chl05_ablation.csv`、`artifacts/chl05_config.json` 不进 Git。
- `ablation` 终端打印汇总表，CSV 写逐 seed 原始行；列名不同，正文已说明。
- 读数受 CPU/BLAS/版本影响；换机器要重新记录，不把本机数字当模型质量结论。

## 4. 边界

- `pytest` 是软件测试；loss/acc 是训练读数，不是模型能力评测。
- 不做模型卡；合成数据不建数据卡；若后续换成真实数据集，按基础上第 28 章补。
- 不写 GPU/AMP/分布式结论；本章 CPU-only。
- 不把 seed 波动写成置信区间；mean±std 只是 3 个 seed 的描述统计。
