# 第 4 章数据与读数记录

## 1. 合成数据

- 名称：8 维合成二分类（教学构造）。
- 生成：`data.make_debug_data(n_samples=1024, in_dim=8, seed=404)`。
- 形状：`x (n, 8)`、`y (n, 1)`；`float32`；标签 0/1，两类各一半。
- 前 2 维：两月牙（上弧圆心 (0,0)，下弧圆心 (1,0.5)，再翻到下方）；
  后 6 维：`N(0, 0.5)` 噪声。
- 切分：`split_data(..., val_ratio=0.2, seed=7)` 分层切分，默认 820/204。
- 标准化：基线用 **train 的均值/标准差**，val 复用 train 统计量；
  `no-scale` 故障跳过标准化并把输入放大 1000 倍。
- 边界：**不是拾光集市平台数据，不对应真实字段**；不写入
  `docs/case-shiguang.md`，不新增案例圣经 §6.x；只用于训练调试的机制
  读数，不写模型能力结论。

## 2. 模型与基线

- `DebugMLP(in_dim=8, hidden=32, depth=2)`：8→32→32→1，Sigmoid 隐藏层，
  输出 1 个 logit；无 BN/Dropout（第 5 章再讲）。
- `LinearModel`：单层线性，用于“容量不足”对照。
- 优化器：SGD；baseline 默认 `lr=0.5, batch_size=64, epochs=300`。
- 损失：`BCEWithLogitsLoss`；`double-sigmoid` 故障在模型末尾再加 sigmoid。
- 参数量：`DebugMLP(8,32,2)` 为 1,377；`LinearModel(8)` 为 9。

## 3. 十种故障（与 `bugs.py` 1:1）

| flag | 层 | 注入点 |
|---|---|---|
| `no-scale` | 数据 | 跳过标准化，x×1000 |
| `misalign` | 数据 | 独立打乱 y |
| `nan` | 数据 | 前 `batch_size` 行第 0 列置 NaN |
| `double-sigmoid` | 模型/损失 | forward 末尾 sigmoid，仍用 BCEWithLogitsLoss |
| `zero-init` | 模型/损失 | 所有 Linear 权重/偏置置零 |
| `capacity` | 模型/损失 | 换成 `LinearModel` |
| `lr-high` | 优化/超参 | `lr=10` |
| `lr-low` | 优化/超参 | `lr=1e-5` |
| `no-zero-grad` | 代码/工程 | 训练循环跳过 `zero_grad()` |
| `partial-optimizer` | 代码/工程 | optimizer 只拿最后一层参数 |

## 4. 读数记录（主编本机复跑）

环境行：Windows 10.0.26300 x64；Python 3.12；PyTorch 2.15.0+cpu；
seed=404；CPU 型号未采集。

```text
command: python main.py baseline --seed 404
final_train=0.0113  final_val=0.0223  val_acc=0.990  status=ok
# initial_loss 改用 0/1 各半 batch；旧的 0.7977 来自单类 batch，作废。

command: python main.py init-loss --seed 404
batch_label_mean=0.500  baseline=0.6931
label_mean=0.500  x_mean=0.000  x_std_mean=1.000  x_std_min=1.000
nan_count=0  inf_count=0  label_nan_count=0  label_inf_count=0
constant_columns=0  duplicate_columns=0  row_count_match=True
# initial_loss/gap 见新输出；旧的 0.7977/+0.1046 作废。

command: python main.py smoke
smoke_loss=0.7120  params_changed=True  PASS

command: python main.py overfit-batch --batch-size 16 --steps 200
# healthy PASS；--bug misalign FAIL（混合 batch，旧 32 条单类读数作废）

command: python main.py lr-probe --lrs 1e-4,1e-3,1e-2,1e-1,1 --csv artifacts/chl04_lr_probe.csv
last_loss: 0.6969 / 0.6959 / 0.6921 / 0.6886 / 0.4732
```

`atlas`（512 条、60 epochs）中仍有效：`lr-high` final 0.1982/ok；
`no-zero-grad` 0.2176/ok（final grad_norm 2.1581，baseline 约 0.04）；
`partial-optimizer` 0.6708/stuck；`capacity` 0.2333/val_acc 0.843/ok；
`no-scale` final 0.3033/ok。`capacity` 的单批 0.0074/1.0 和
`no-scale` 的初始 0.7924 来自单类 batch，已作废。其余 flag 见 CSV。

- `symptom --all` 的 CSV 放 `artifacts/chl04_symptoms.csv`，不进 Git。
- `repro` 的 JSON 放 `artifacts/chl04_repro.json`，不进 Git。
- 第 5 轮复核：pytest 24 passed / 8 skipped；ruff check/format 通过；Quarto/CI 未跑。

## 5. 边界

- `pytest` 是软件测试；loss/acc 是训练读数，不是模型能力评测。
- 本章不产出模型卡；模型卡留第 11 章 P2。
- 不写 GPU 结论；GPU 非确定性只在正文 L3/选做里点名。
