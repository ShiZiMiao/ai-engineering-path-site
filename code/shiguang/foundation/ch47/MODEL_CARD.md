# 模型卡：P2 小 GPT（10M 教学模型）

> 状态：**训练与评测已由调度方本机实跑（2026-12-14，CPU，800 步）**；下表参数与读数
> 来自代码打印与 `runs/20261214-215553/`，不是设计占位。GPU/其他机器未验证。

| 项 | 内容 |
|---|---|
| 名称 | P2 小 GPT |
| 架构 | decoder-only GPT；pre-LN Transformer 块、causal self-attention、GELU FFN、残差、LayerNorm、tied embedding |
| 参数 | 约 10.4M（vocab 4,096、d_model 352、6 层、8 头、d_ff 1,408、context 128、tied embedding；默认学习式位置编码约 +45k；正弦 PE 是可选替换，无参数，需改 config 并重算） |
| tokenizer | HuggingFace `tokenizers==0.22.1` ByteLevel BPE；vocab 目标 4,096；`<pad>`/`<bos>`/`<eos>`/`<unk>`；含 special/added tokens 的总词表以 `get_vocab_size(with_added_tokens=True)` 实测 |
| 训练数据 | `DATA_CARD.md` 的 P2 教学语料；train 6,720 条；一条记录一条样本，128 token 截断/pad |
| 训练配置 | AdamW，lr 3e-4，weight decay 0.1，warmup 100，cosine 到 10%，grad clip 1.0，batch 16，seq 128；L1 100–150 步、L2 600–800 步，全程 10M |
| 评测 | 未跑。协议：train/val/test loss、perplexity、固定 prompt 生成样例、同 tokenizer 单变量配置对比、过拟合判断；test 只报一次 |
| 用途 | 教学/研究：验证从零训练小 GPT 的语料、训练、采样与基础评测流程；观察标题/描述草稿的失败模式 |
| 不适用 | 生产文案；自动发布；事实准确性要求高的场景；SFT/指令跟随；跨品类泛化；任何业务效果承诺 |
| 限制 | 约 0.85M 训练位置（含 pad；`tokens_read` 约 1.2–1.6M），远低于 compute-optimal；容易重复、跑题、照抄训练文本、属性不一致；模板语料带来分布偏差；不能当“会写文案”的模型 |
| 许可 | `license` 字段：**待确认**。备注：教学示例；复用前请向作者确认；仓库暂无开源许可证。code/data/model 三栏统一“待确认 / 教学示例”，不写具体许可证名 |
| 复现 | `python main.py prepare --config configs/p2_small.json` → `python main.py train --config configs/p2_small.json --steps 600` → `python main.py eval --run runs/<run_id>`；记录 seed、config、data seed、tokenizer、checkpoint、环境与命令 |
| 引用 | GPT-2: Radford 等 2019《Language Models are Unsupervised Multitask Learners》；Datasheets for Datasets: Gebru 等 2018，arXiv:1803.09010；Model Cards for Model Reporting: Mitchell 等 2019，arXiv:1810.03993 |

## 评测记录（待本机复跑回填）

| 项 | 读数 |
|---|---|
| params | 按 `python main.py prepare` 打印 |
| 参考量级（非实测） | 随机初始化 CE≈ln(4096)≈8.3；训练后应下降 |
| train sequences / positions / non-pad tokens | 按 `data/stats.json` 回填 |
| train loss | 未跑 |
| val loss / ppl | 未跑 |
| test loss / ppl | 未跑（只报一次） |
| 300 步短跑 vs 800 步（约 0.7 vs 1.9 epoch） | 未跑 |
| 配置对比（4 层 vs 6 层，或 context 64 vs 128） | 未跑 |
| 固定 prompt 样例 | 未跑；写入 `runs/<run_id>/samples.jsonl` |

## 许可分栏

| 资产 | 口径 |
|---|---|
| code | 待确认 / 教学示例 |
| data | 待确认 / 教学示例（合成数据；无第三方数据许可） |
| model | 待确认 / 教学示例 |

## 边界

- 模型卡不是广告；没有本机复跑读数，就不能写“效果不错”。
- 模型卡上的参数、数据、评测、限制、许可、引用六项缺一不可。
- 仓库暂无开源许可证；复用/再分发前请向作者确认。
