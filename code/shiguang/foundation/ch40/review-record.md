# 第 4 章代码审查记录（训练调试）

> 结论：内容评审通过（2026-12-14）；第 5 轮复核 pytest 24 passed / 8 skipped、ruff check/format 通过；Quarto/CI 未跑。

## 意图

用 8 维合成二分类、小型 Sigmoid MLP 和十种故障注入，把“loss 不降”
拆成可观察症状、三个探针和可复跑记录。主线 CPU-only；不依赖 GPU、
API key 或网络；不写模型能力结论。

## 改动

- 新增 `code/shiguang/foundation/ch40/`：
  - `data.py`：两月牙 + 6 维噪声；分层切分；train 统计量标准化；
    NaN/标签错位注入。
  - `model.py`：`DebugMLP`（Sigmoid，默认 8→32→32→1）、`LinearModel`、
    `zero_init`。
  - `train.py`：`TrainConfig`、seed、五步循环、十种故障注入、逐层梯度/
    参数 delta、读数分类。
  - `probes.py`：初始 loss、单批过拟合、lr/激活/梯度探针。
  - `bugs.py`：十种故障注册表；§2 表与 §6 atlas 共用。
  - `repro.py`：config 快照、同 seed 复跑、smoke test。
  - `main.py`：`baseline`/`init-loss`/`overfit-batch`/`lr-probe`/
    `symptom`/`repro`/`smoke`。
  - `practice.py`：必做 TODO 1–5 + L3 TODO 6–8。
  - `tests/`：数据、模型、训练、探针、复现、练习 skip。
  - `make_figures.py`：图 1/2/4 的 light/dark SVG 生成器。
  - `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`requirements.txt`、
    `pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-lower/04-training-debugging.qmd`。
- 新增 `book/assets/images/chl04/` 下 3 组 6 个 SVG；图 3 为正文 Mermaid。
- 同步 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、`STYLE.md`；
  新增 `.github/workflows/chl04.yml`；`_quarto-publish.yml`、
  `code/shiguang/foundation/published.txt` 未改。

## 我跑了什么

- **写作会话未执行 Python、pytest、ruff、Quarto 或 CI**（沙箱限制）。
- **主编本机复跑（第 1 轮审核输入）**：
  - `baseline`: final_train 0.0113, final_val 0.0223, val_acc 0.990；旧的 initial 0.7977 来自单类 batch，作废。
  - `init-loss`: 旧 0.7977 / baseline 0.6931 / gap +0.1046 来自单类 batch，作废；修复后看 `batch_label_mean` 与同 batch baseline。
  - `lr-probe`: last_loss 0.6969 / 0.6959 / 0.6921 / 0.6886 / 0.4732（有效；`1.0` 最低），命令带 `--csv`。
  - `smoke`: 0.7120。
  - atlas: `lr-high` 0.1982/ok；`no-zero-grad` 0.2176/ok（final grad_norm 2.1581，baseline 约 0.04）；`partial-optimizer` 0.6708/stuck；`capacity` 0.2333/0.843/ok；`no-scale` final 0.3033/ok。`capacity` 单批 0.0074/1.0 与 `no-scale` 初始 0.7924 来自单类 batch，作废。
- 复跑暴露：`torch.flatnonzero` 不存在（12 个测试失败）、`zero-init` 测试断言过强、正文读数与实跑不符；本轮已改。**第 5 轮复核：pytest 24 passed / 8 skipped；ruff check/format 通过；Quarto/CI 未跑。**

## 我查了什么（静态核对）

- 十种故障与 `bugs.py`、§2 表、§6 atlas 名称一致；四层 3/3/2/2。
- 基线标准化只用 train 统计量；`no-scale` 跳过标准化并 x×1000。
- `nan` 在标准化之后从数据侧注入 x 与标签；`misalign` 在切分前独立打乱 y。
- `data_health` 分别统计 x/标签 NaN/Inf、常量列、重复列、行数一致。
- `zero-init` 只在模型侧置零；`partial-optimizer` 只把最后一层交给 SGD。
- `no-zero-grad` 只在训练循环跳过清梯度；其余路径仍 `model.zero_grad`。
- `TrainConfig` 含 optimizer/device；baseline/repro 的 config 快照 command 记录实际参数。
- 初始 loss 基线：平衡二分类 ln2；不平衡用 p 的熵；C 类/回归只在正文
  一句带过，不写成脚本输出。
- 单批过拟合 PASS 判据 `final_loss < 0.05 and acc >= 1.0`；只作诊断。
- 同 seed 复跑比较 initial/final loss，默认容差 1e-6；GPU 未验证。
- 路径：正文 `book/foundation-lower/04-training-debugging.qmd`；图片
  `../assets/images/chl04/`；代码 `code/shiguang/foundation/ch40/`；未写到
  其他册/章。

## 发现与修正

- `torch.flatnonzero` 在 torch 2.15.0+cpu 不存在；改为
  `torch.nonzero(...).flatten()`。
- 初始 loss / overfit / lr-probe 原来取排序后 `x_train[:n]`（全是 0 类）；
  改为 `take_balanced_batch`（0/1 各半）并断言 overfit batch 含两类；
  baseline 用同一 batch 的 `batch_label_mean` 算。旧 initial 0.7977 来自
  单类 batch，作废；lr-probe 0.6969/0.6959/0.6921/0.6886/0.4732 有效。
- `zero-init` 测试原来断言训练后 `net.0.weight` delta 恒为 0，实际
  `tiny_config` 2 epoch 约 6.9e-06（默认配置约 1.3e-05）；改为断言“首步隐藏层梯度为 0”。
- `nan` 原来只注入 x、`data_health` 只统计 x；改为 x/标签都注入，并分别统计。
- `data_health` 补常量列、重复列、行数一致；`x_std_min` 避免常量列被平均掉。
- `TrainConfig` 补 `optimizer`/`device`；config 快照的 command 记录实际参数。
- `no-scale` 必须跳过基线标准化，否则“输入尺度”这条原因相对基线无法
  复现；已在 `build_dataset` 分支处理。
- `partial-optimizer` 若用 `optimizer.zero_grad()`，未被优化的层梯度会
  跨步累积；改为 `model.zero_grad()` 清全部梯度，只让 optimizer 更新
  最后一层，故障更可归因。
- 正文 atlas 按主编复跑更新：`capacity` 全量 0.2333/0.843/ok；旧的单批
  0.0074/1.0 来自单类 batch，已作废，不再说“单批也过拟合不了”。
- 图号按正文首次出现：图 1 曲线、图 2 地图、图 3 Mermaid、图 4 三探针；
  图 1/4 明确标“示意”，图 4-4 左栏不再写具体初始值、右栏标“1.0 最低”。
- 官方入口补到正文；`activation-report` 补 CLI。

## 残余风险

- 第 5 轮复核 pytest 24 passed / 8 skipped、ruff check/format 通过；Quarto/CI 未跑。
- `capacity` 全量 0.2333/0.843/ok，不能当容量不足阳性例；旧的单批
  0.0074/1.0 来自单类 batch，已作废；正文改成“单批 PASS 不能排除容量不足”。
- `lr-high`/`no-zero-grad`/`no-scale` 在短跑里 final 仍 ok；正文已按实际
  读数写，不再声称“必然 NaN/震荡”。
- 同 seed 在 CPU 上可能受 BLAS/线程影响；用容差比较，不承诺逐位一致。
- Mermaid 图 3 尚未渲染核对；Quarto/CI 未跑。
- 图 1/4 仍是机制示意，不是实测图；正文已标明。
- 未 commit、未发布；`_quarto-publish.yml` 与 `published.txt` 未加本章。
