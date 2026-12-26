# 第 42 章数据与读数记录

## 1. 合成数据说明（按合成数据说明/数据卡清单）

- **名称**：三分类合成商品图（教学构造）。
- **来源**：运行时合成，`data.make_dataset` / `make_splits` 生成；不下载、
  不读取真实图片。
- **许可**：项目自有；不使用第三方图片/数据集；无版权与肖像权问题。
- **字段**：`x (N,3,32,32)` float32，值域 `[0,1]`；`y (N,)` int64，
  类别 `0=keyboard`、`1=headphones`、`2=cookware`。
- **缺失值**：无；每张图都是完整数组，标签无缺失。
- **生成脚本**：`code/shiguang/foundation/ch42/data.py`；绘图用 NumPy 切片/掩码，
  不用 PIL/torchvision。
- **seed**：`data_seed=606`、`split_seed=17`、训练 `seed=606`（`compare`
  用 0/1/2）。
- **规模/切分**：每类 300 张，共 900 张；每类 120/90/90，即
  train 360、val 270、test 270。
- **随机因素**：背景色（4 选 1）、物体颜色（全局 5 色，与类别无关）、
  中心位置（0.28–0.72）、尺度 0.72–1.08、90° 旋转（p=0.45）、
  随机遮挡（p=0.45）、背景短线（p=0.65）、亮度 0.88–1.12、像素噪声；
  标签只由形状决定。
- **个人信息**：无；不包含真实用户、订单或商品数据。
- **边界**：不是拾光集市平台数据，不是真实商品照片；不建数据卡/模型卡；
  P3 见第 56 章。

## 2. 模型与训练配置

- `FlattenMLP`：`(3,32,32)` 拉平 → Linear 3072→64 → ReLU → Linear 64→3；
  参数量 `196867`。
- `SmallCNN`：Conv3×3(3→8)-BN-ReLU-Pool → Conv3×3(8→16)-BN-ReLU-Pool →
  Conv3×3(16→32)-BN-ReLU-GAP → Linear 32→3；参数量 `6243`。
- 损失：`nn.CrossEntropyLoss`（logits + 类别索引，不在模型里套 softmax）。
- 优化器：AdamW，`lr=1e-3`、`weight_decay=1e-4`；batch 32；固定 12 epochs；
  不早停；按 val loss 保留 best checkpoint。
- test：只对最终模型读一次；不参与调参/选增强。
- 环境：Windows，Python 3.12.10，PyTorch 2.15.0+cpu（写作时版本），CPU-only。

## 3. 读数记录（主编/试读复核）

> 作者起草时未执行 Python/pytest；主编复核 `pytest` 通过、代码可启动。
> 以下为新默认配置（每类 120/90/90）的复核读数。

| 命令 | 关键读数 |
|---|---|
| `shapes` | `total_params=6243`、`mlp_params=196867`、`receptive_fields=[3,4,8,10,18]`、`gap_rf=46` |
| `baseline --model mlp --seed 606` | params=196867；train=0.464、val=0.519、best_epoch=11 |
| `baseline --model cnn --seed 606` | params=6243；train=0.967、val=0.967、best_epoch=8 |
| `train --model cnn --augment basic --seed 606 --test` | test loss=0.3255；acc=0.989；per-class=`[0.9778, 1.0, 0.9889]`；混淆矩阵（行真实/列预测）=`[[88,0,2],[0,90,0],[0,1,89]]` |
| `compare --augs none,basic,strong --seeds 0,1,2` | none `0.9210±0.0778` / loss `0.3081±0.1068` / train `0.9824` / best `10.3`；basic `0.9173±0.0493` / `0.3016±0.0520` / `0.9806` / `11.0`；strong `0.9074±0.0676` / `0.3462±0.0576` / `0.9370` / `10.3` |
| `smoke` | PASS（主编复核） |

- `artifacts/ch42_aug.csv` 不进 Git。
- 读数受 CPU/BLAS/版本影响；换机器要重新记录，不把本机数字当模型质量结论。
- 三档增强差异在 seed 波动内，没有清晰提升；`strong` 更差。
- 图 6.3 只展示四种输入，不画柱状图；读数以表 6.3 / CSV 为准。

## 4. 增强参数

- `none`：identity；val/test 始终 identity。
- `basic`：水平翻转 `p=0.5`；随机裁剪/平移 `max_shift=3`（replicate padding）。
- `strong`：翻转 `p=0.5`；裁剪/平移 `max_shift=4`；亮度 `±0.25`；
  对比度 `±0.25`。
- 增强只用 `torch` tensor 操作；`num_workers=0`；同一 seed/同代码/同版本
  可复现；换 worker 数或版本可能改变结果。
- 增强只报本章合成数据读数，不外推真实商品图。

## 5. 边界

- `pytest` 是软件测试；loss/acc 是训练读数，不是模型能力评测。
- 不做模型卡；合成数据不建数据卡；若后续换成真实数据集，按基础上第 28 章补。
- 不写 GPU/AMP/分布式结论；本章 CPU-only。
- 不把 seed 波动写成置信区间；mean±std 只是 3 个 seed 的描述统计。
- 不写 P3 的 300 张标注集、标注一致性或成本曲线；这些在第 56 章。
