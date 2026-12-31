# EVAL：第 56 章 P3 评测协议与回填表

> 本文件给协议与读表规则；读数按本机复跑回填，不预填未复跑的数值。
> test 60 图/24 item；不报显著性；3 seed（2004/2005/2006）已回填。

## 1. 协议

- 切分：按 item 72/24/24；同一 item 的 2–3 张图不跨 split。
- 选择：epoch 用 val 选；字段预填阈值用 val 定；路线选择用 val + 成本。
- test 纪律：`eval` 对最终模型评一次 test；`train`/`curve` 只评 val；`compare` 用同一批 test 预测重算 CNN 指标，不回调参数；`prefill` 只用 val 定阈值并报 val 覆盖率/错误率，不评 test。
- 指标：逐维 accuracy、联合 exact、95% Wilson 区间、混淆矩阵、切片、item 多图一致性。
- 路线：手填（构造基线）/ CNN / OCR+规则（文字子集）/ CNN+OCR / VLM（未实测）。
- 成本：标注人时（估算）+ 训练分钟（本机实测）+ 推理秒/千张（本机实测）+ VLM 图像 token/千张（估算）；不折金额、不填默认单价。

## 2. 回填表（读数从 `results/` 取）

| 项 | 位置 | 状态 |
|---|---|---|
| 逐维 raw agreement/kappa | `results/agreement.json` | 已回填 |
| `gold` vs `truth` | `results/agreement.json` | 已回填 |
| 标注人时 | `results/annotation_cost.json` | 已回填（7.52 h） |
| 手填基线 | `results/seller.json` | 已回填（joint 0.5；CI [0.3773, 0.6227]；item 一致性 24/24=1.0000；`seller` 单跑） |
| CNN 3 seed（val） | `results/train.json` | 已回填（2004/2005/2006 = 0.55/0.60/0.6667，范围 0.55–0.6667） |
| test 逐维/联合/区间/切片 | `results/eval.json` | 已回填（joint 0.6） |
| OCR 文字子集 | `results/ocr.json` | 已回填（text exact 0.4；by_blur 0/1/2） |
| 字段预填阈值/覆盖率/错误率 | `results/prefill.json` | 已回填（阈值 0.65；val 6.67%/0） |
| 路线对比 | `results/routes.json` / `results/compare.csv` | 已回填（三维/四维分列） |
| 数据效率（val） | `results/curve.csv` | 已回填（54→72 回落） |
| 成本/人工确认 | `results/cost.json` | 已回填（训练 0.19min；推理 1.24/0.84/2.08 秒/千张） |
| 工程门/测试/CI | — | 已实跑通过（2026-12-23） |

## 3. 读表规则

1. 先看覆盖维度：OCR 只覆盖文字子集；CNN+OCR 的联合是**四维**（三维 + text），不能和 CNN 的三维联合直接比。
2. 再看区间：60 图/24 item 的 Wilson 区间很宽；2–3 个点的差异不足以说“显著”。
3. 再看切片：总 accuracy 会掩盖暖光/遮挡/成色边界；切片读数比总数更能说明问题。
4. 再看 item 一致性：同一 item 的多图预测不一致的样例，正是“转人工”的候选。
5. 最后看成本：标注人时是估算，训练分钟/推理秒是实测，VLM token 是估算；四列分开读，不折成一个“总成本”。

## 4. 结论边界

- 只写“本机合成数据读数”，不写“CNN/VLM 在本数据上达到 X%”作为模型能力。
- 不写“显著提升”；不写真实价格/榜单/产品名。
- VLM 准确率“未实测”；VLM 成本“估算”；VLM 点不进实测曲线。
