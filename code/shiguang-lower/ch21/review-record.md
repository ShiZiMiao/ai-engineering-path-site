# Review Record：第 21 章代码

## 意图

用 CPU 可运行的 32×32 条件扩散小模型，演示加噪/去噪、噪声预测、条件注入与 CFG；配代理评测与成本账，作为第 21 章正文的可复跑实现。

## 改动

- `config.py`/`configs/diffusion.json`：数据、seed、模型、训练、评测配置。
- `data.py`：1,200 张 32×32 合成图、24 组合、按组合 18/3/3 切分。
- `prompt.py`：受控模板 → 三属性解析；未知/歧义提示报错。
- `model.py`：时间/条件嵌入 + U-Net 风格 CNN。
- `diffusion.py`：线性 beta schedule、`q_sample`、DDPM/DDIM、网格。
- `train.py`：噪声预测 MSE、条件 dropout、val、checkpoint。
- `classify.py`：真实 train 上训练属性分类器，真实 val 报上限。
- `evaluate.py`：条件 vs 无条件、属性准确率、唯一组合/熵。
- `cost.py`：CPU 秒/步、每千张外推、峰值内存。
- `metrics.py`：准确率/混淆矩阵/唯一组合与熵。
- `main.py`、`tests/`、`README.md`、`DATA_CARD.md`、`MODEL_CARD.md`、`RUNS.md`、`CHECKLIST.md`。

## 我跑了什么

- **本机已跑（2026-12-16）**：`data`、`forward`、`train`、`train --all-null`（1 epoch/10 步冒烟）、`classify`、`sample`、`cond`、`cfg`、`eval --split val`、`cost`；读数见 `RUNS.md` 与 `results/`。
- **待调度方实跑**：L1 300 步与 full train 的 loss 历史/曲线、`test`、`all --smoke`、`pytest`、`ruff`、`compileall`、`quarto render`、CI。
- 代码按现有 ch19/ch20 的结构与命名写；数据计数、seed、切分由配置与 `plan_combos()` 断言检查。

## 我查了什么

- 正确性：`q_sample` 形状/公式；DDPM 后验均值/方差；DDIM 时间步顺序；CFG 公式；条件 dropout 的 null 索引。
- 边界：未知提示报错；test 只评一次；DDPM 200 步与 DDIM 少步分开；无 GPU/网络依赖。
- 安全/隐私：合成数据、无 PII、无真实图片；不写模型名/版本/价格。
- 性能：32×32、约 0.3M 参数、CPU 目标；DDPM 200 步 16 张采样 2.448 秒；峰值 RSS 226.5 MB。
- 数据：1,200/24/50/18-3-3；每个属性值在 train 出现；与 §6.23/§6.24 不复用。

## 发现

- 未发现阻塞性代码问题；以下为待复跑确认项：
  - `torch.unique_consecutive` 的时间步顺序是否符合预期（应保持降序）。
  - Windows `ctypes` 峰值内存探针是否可用；失败时返回 `None`。
  - 生成图上的可辨性/切片表现未验证；分类器真实 val 1.0 只说明真实 val（且 val 无“书”）。
  - `matplotlib` 保存 32×32 图的默认插值是否适合肉眼检查（网格用 nearest）。

## 结论

- 旧版代码已跑通 data/train/classify/eval_val/cost；**本轮新增的 loss 历史/曲线、cost 秒/步、L1 `--all-null` 路径需复跑验证**；test、smoke 与工程门待调度方实跑，不把未跑写成通过。
- 首次复跑按 `CHECKLIST.md` 执行；未通过项回到本记录补读数/修复。

## 残余风险

- 当前默认 `artifacts/model.pt` 与 `results/train.json` 是 all-null 冒烟；`load_model` 会拒绝用它们跑默认 `sample`/`cond`/`eval`/`cost`；L1 采样用 `sample --run-name l1`，full train 重跑后恢复默认。
- test、smoke 未跑；L1 300 步/full train 的逐 epoch loss 历史/曲线、ruff/format/compileall/pytest/quarto/CI 待调度方实跑。
- macOS/Linux、真实 GPU、预训练 T2I、FID/CLIPScore 均未验证且不在本章范围。
- 手写 SVG 未在 Quarto 双主题下渲染验证。
