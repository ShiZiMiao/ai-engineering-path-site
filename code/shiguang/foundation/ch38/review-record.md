# 第 2 章代码审查记录（PyTorch 入门）

## 意图

把第 1 章“手写前向/反向 + NumPy 训练”换成 PyTorch 的最小工程闭环：
张量、autograd、Dataset/DataLoader、五步训练循环、`train()`/`eval()`、
`state_dict` 保存/加载。数学不变：隐藏层 Sigmoid、BCE、1/n 平均；
`autograd-check` 用第 1 章解析梯度逐项核对。AMP、梯度累积、显存优化、
OOM、profiling 留给第 3 章；Adam/优化器对比留给第 5 章。

## 改动

- 新增 `code/shiguang/foundation/ch38/`：
  - `data.py`：XOR 四点；两月牙 300 点（`seed=411`、`noise=0.10`）；
    分层切分 240/60（切分 `seed=7`）；
  - `dataset.py`：`PointDataset(Dataset)`、`make_datasets`、`make_loaders`；
  - `model.py`：`MLP(nn.Module)`，隐藏层 Sigmoid，输出 logits；
  - `reference.py`：第 1 章解析前向/反向，供 autograd 对照；
  - `train.py`：`set_seed`、`resolve_device`、`train_one_epoch`、`evaluate`、
    `fit`、`predict_proba`、`save_checkpoint`、`load_checkpoint`；
  - `main.py`：`tensor-report`、`batches`、`train`、`predict`、
    `autograd-check`、`save-load`、`mode-demo`；
  - `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
  - `tests/`：数据、Dataset/DataLoader、autograd、训练/验证、保存/加载、
    练习 skip；
  - `make_figures.py`：5 组 light/dark SVG；图 5 实跑；
  - `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`requirements.txt`、
    `pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-lower/02-pytorch-basics.qmd`。
- 新增 `book/assets/images/chl02/` 下 5 组 10 个 SVG；图 5 已由 `make_figures.py` 实跑生成。
- 同步 `book/_quarto.yml`、`part-4.qmd`、`STYLE.md`、`DEPENDENCIES.md`、
  `GLOSSARY.md`；`_quarto-publish.yml`、`published.txt` 未加本章。
- 新增 `.github/workflows/chl02.yml`；未在 GitHub Actions 实跑。

## 我跑了什么

- **写作会话未执行 Python、pytest、ruff、Quarto 或 CI**（沙箱禁止命令）。
- **主编本机复跑（已提供）**：
  - `torch 2.15.0+cpu`；
  - `train --data xor --epochs 3000`：`train_loss=0.0114`、`eval_loss=0.0114`、`eval_acc=1.000`，FAIL（loss ≥0.01）；
  - `train --data xor --epochs 4000`：`eval_loss=0.0069`，PASS；
  - `pytest tests/test_practice.py`：10 个 skip（实跑 `ssssssssss`）；
  - `autograd-check`：`loss=0.300999`，W1/b1/W2/b2 四项 max relative error 均为 `0.00e+00`（PASS）；
  - `save-load`：`max_abs_diff=0.00e+00`；加载前后 evaluate 一致性由脚本打印；默认已改 4000 epochs，保存前检查 4/4，旧 500 checkpoint 会被拒绝；
  - `mode-demo`：train 模式 `max_abs_diff=0.170641`，eval 模式 `0.000000`；
  - `make_figures.py`：生成 5 组 SVG 与 `artifacts/ch02_curve.csv`；图 5 最终 `train 0.0114`、`val 0.0046`、`val_acc 1.000`（seed=7、800 epochs）；
  - `ruff` 前置检查发现 I001，已修 import 排序，待复跑；
  - `artifacts/` 下有 `xor_state.pt`、`xor_checkpoint.pt`，为 `save-load` 产物。
- 未提供：Quarto、CI 的复跑读数。

## 我查了什么（静态核对）

- 形状：`nn.Linear(2, 8)` 的 weight 为 `(8, 2)`；第 1 章 `W1` 为 `(2, 2)`，
  装进模型时转置；`nn.Linear(8, 1)` 的 weight 为 `(1, 8)`，与第 1 章
  `W2 (8, 1)` 互为转置。`autograd-check` 用 `grad.T` 比较。
- `BCEWithLogitsLoss(reduction="mean")` 的梯度对 logits 为
  `(sigmoid(logits) - y) / n`，与第 1 章 `delta2/n` 一致；模型输出 logits，
  报告概率时才 `torch.sigmoid`。
- 数据：两月牙 300 → 分层 240/60；batch 32 → 训练 `ceil(240/32)=8` 批
  （7×32+16），验证 `ceil(60/32)=2` 批（32+28）；XOR 4 点 → 1 批。
- `DataLoader` 默认 `drop_last=False`、`num_workers=0`；训练 shuffle 用
  `generator` 固定；验证不 shuffle。
- `.grad` 默认累加；`optimizer.zero_grad()` 清空；`model.eval()` 只切模式，
  `torch.no_grad()` 才关图；`evaluate` 两者都用。
- `state_dict` 只存参数/缓冲区；`load_state_dict` 要求同结构；checkpoint
  额外存 optimizer/epoch/config/seed；`torch.load(weights_only=True)` 只加载
  张量/基础类型，不加载来源不明文件。
- 路径：正文 `book/foundation-lower/02-pytorch-basics.qmd`；图片
  `../assets/images/chl02/`；代码 `code/shiguang/foundation/ch38/`；未写到其他册。

## 发现与修正

- `nn.Linear` 的 weight 布局与第 1 章相反，已在 `reference.py`、
  `autograd-check`、正文 §2/§3 写明转置。
- 主模型默认 `hidden=8`，减少 2-2-1 在随机初始化下的偶发不收敛；
  `autograd-check` 仍固定 2-2-1，与第 1 章逐项对照。
- 主模型/checkpoint 不含 Dropout/BN；`mode-demo` 单独建带 `nn.Dropout(0.5)`
  的临时模型，避免把正则化提前到本章。
- `artifacts/` 与 `*.pt` 加入章节目录 `.gitignore`；实跑读数写
  `DATA_NOTES.md`/本记录，不提交 checkpoint。
- 图 5 由 `make_figures.py` 实跑生成；读数与图来自同一次运行。
- 正文分节里 §5 集中讲五步/train-eval/fit，篇幅最长；按任务书裁决 4
  “节长按估算、不按单节字数验收”，在此记录。

## 残余风险

- **未执行（写作会话）**：Python/Quarto/CI；已由主编复跑的部分见“我跑了什么”。
- **训练收敛**：XOR 默认已改 `hidden=8`、`lr=0.5`、`seed=7`、4000 epochs；
  主编本机 3000 epochs 为 loss 0.0114/FAIL，4000 epochs 为 0.0069/PASS。
- **两月牙**：默认命令 `--epochs 800 --lr 1.0 --hidden 8`；本机实跑 `val_loss=0.0046`、`val_acc=1.000`（seed=7）；60 点验证集读数有噪声。
- **PyTorch 版本/API**：本机 `torch 2.15.0+cpu` 已锁进 requirements；`torch.load(weights_only=True)` 的默认值与支持类型、
  `BCEWithLogitsLoss` 行为仍需按版本核对。
- **GPU 分支**：本机无 GPU，`.to(device)` 的 CUDA 分支未验证。
- **图 5**：已由 `make_figures.py` 实跑生成；`artifacts/ch02_curve.csv` 保留逐 epoch 读数。
- **跨平台**：Linux/macOS/CI 未验证；`chl02.yml` 未在 GitHub Actions 实跑。
- **文档同步**：`_quarto.yml`/`part-4.qmd`/`STYLE.md`/`DEPENDENCIES.md`/
  `GLOSSARY.md` 已按本任务书同步，但未渲染验证；G1 待主编复核。

## 结论

代码与正文已落盘；静态结构、形状、1/n 口径与路径已核对。主编本机已复跑
XOR 3000/4000、torch 版本、practice skip、`autograd-check`、`save-load`、
`mode-demo` 与 `make_figures.py`；ruff/format/compileall/pytest 全量与
Quarto/CI 未复跑，L2 工程门未完成；G1/G3/G4/G5/G7/G8 为静态通过或待复核。
