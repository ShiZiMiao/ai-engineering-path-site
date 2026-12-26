# 第 8 章代码审查记录（review record）

> 状态：内容评审通过（主编 + 试读）；代码已冻结。工程门（pytest/ruff/
> compileall/quarto/CI）待调度方实跑。训练读数与耗时没有实测，正文用
> “按本机复跑回填”占位。本文记录意图、改动、静态核对与残余风险，不把推算写成实测。

## 1. 意图

用一套与第 7 章同源的合成工单，把自注意力、多头、位置编码、causal mask
与 pre-LN Transformer 块串成可运行的最小闭环；CPU-only、无 API key、
无预训练模型、无 RNN 基线。

## 2. 改动

- `data.py`：复制第 7 章工单生成器（seed 707/717）、字符级词表、
  padding/mask、`permute_valid_tokens`。
- `attention.py`：手写 `scaled_dot_product_attention`、
  `MultiHeadSelfAttention`、正弦 PE、causal/padding mask、`combine_masks`。
- `model.py`：`TransformerBlock`（pre-LN）与 `TransformerClassifier`。
- `train.py`：训练/评估、accuracy/macro-F1/混淆矩阵/长度分桶。
- `main.py`：`inspect`/`attention`/`heads`/`position`/`causal`/`cost`/
  `train`/`smoke`。
- `practice.py`：TODO 1–7 + L3 TODO 8–10。
- `tests/`：固定张量数学、SDPA oracle（仅测试）、位置、causal、训练 smoke。
- `make_figures.py`：图 8.1–8.4 的 light/dark SVG；图 8.5 为正文 Mermaid。

## 3. 已运行命令

- 本轮沙箱未执行任何 Python/pytest/quarto 命令；因此没有“通过”的运行时证据。
- 需要在调度方本机执行：`pytest -q`、`ruff check .`、
  `ruff format --check .`、`python -m compileall -q .`、
  `python main.py inspect`、`attention`、`heads`、`position`、`causal`、
  `cost`、`train --seed 727`、`smoke`。

## 4. 静态核对

- 数据：720 条、432/144/144、vocab=109、长度 28–43/中位 35（与第 7 章
  同生成器、同 seed；`inspect` 应复现）。
- 参数量：embedding 109×64=6,976；每块 LN 2×64×2=256 + 注意力
  4×64×64=16,384 + FFN 64×256+256 + 256×64+64=33,088，合计 49,728；
  2 块 99,456；末 LN 128；分类头 195；总计 106,755。
- 形状：`x (B,T,64)`、每头 `q (B,4,T,16)`、`scores (B,4,T,T)`、
  `weights (B,4,T,T)`、`logits (B,3)`。
- mask：统一 `True=可见`；padding mask 在 key 侧；causal 为下三角；
  全屏蔽行在 softmax 前置 0、输出置 0，测试检查有限性。
- 位置：正弦 PE 无参数；置换测试 no-PE 接近 0、with-PE 大于 0。
- causal：块内除注意力外都是 position-wise；改最后一个 token，前缀不变。
- 固定 2×2 例子：scaled weights `[[0.6698,0.3302],[0.3302,0.6698]]`；
  no-scale `[[0.7311,0.2689],[0.2689,0.7311]]`。

## 5. 待调度方实跑（工程门）

- pytest/ruff/format/compileall 的退出码与计数。
- `inspect` 的实际输出（尤其 `T` 随 batch 变化）。
- `train` 的 val/test accuracy、macro-F1、best epoch、loss；正文表 8.6
  只保留第 7 章 RNN 的已有读数，Transformer 行用“按本机复跑回填”。
- `position` 的 with-PE 差异是否稳定大于阈值；`causal` 的前缀差是否为 0。
- `make_figures.py` 未运行；提交的 SVG 为手写同布局版本，重跑脚本会覆盖，需运行后对比/微调。
- `F.scaled_dot_product_attention` 在目标 torch 版本的数值对照（测试 oracle）。
- macOS/Linux 未验证；`torch==2.15.0+cpu` 是 requirements 的复现锁定版本。

## 6. G1–G8 自检

| 门 | 状态 | 说明 |
|---|---|---|
| G1 结构 | 静态通过（待文档同步复核） | 章/代码/图路径一致；part-5 已建 |
| G2 代码 | 待调度方实跑 | 工程门未执行 |
| G3 事实 | 部分 | API/公式静态核对；未联网复核 |
| G4 教学 | 静态通过 | 3 概念簇；L1→L2→L3；无“显然” |
| G5 一致 | 静态通过 | seed/标签/命令/表图号一致 |
| G6 工程 | 待调度方实跑 | README/配置/测试已写；CI 未跑 |
| G7 时效/算力 | 通过（静态） | CPU-only；工具层标注；降级路线 |
| G8 AI 审查 | 待调度方实跑 | 本记录有；运行时证据待跑 |

## 7. 残余风险

- 第 7 章数据已饱和；本章 Transformer 若也饱和，不能据此说结构更好。
- 没有 RNN 基线，正文只做机制对比；表 8.6 的 RNN 行不重跑，表中不设耗时列。
- `position` 的 with-PE 差异依赖初始化；测试阈值可能需按本机读数调整。
- `causal` 的前缀不变是浮点近似；测试用 `atol`，不要求逐位相等。
- 固定 2×2 例子的数值是手算+四舍五入；测试用 `atol=1e-4`。
- 合成模板规律强；高准确率不能推广到真实工单。

## 8. 第 1–2 轮审核修改（2026-12-14）

- `attention.py`：全屏蔽行在 softmax 后把权重置 0，输出自然为 0；不再给均匀 0.5 权重。
- `main.py`：`causal` 改为改最后一个 token id 经 embedding；输出标签改为 `prefix output diff`；`position` 读法改为“接近无序集合”。
- `tests/test_attention.py`：全屏蔽行断言权重为 0。
- `make_figures.py`：图 8.2 底部说明改为“正常行和为 1，全屏蔽行全 0”。
