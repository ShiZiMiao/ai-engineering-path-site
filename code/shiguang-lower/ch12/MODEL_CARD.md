# 模型卡：基础·下第 12 章 SFT/LoRA 教学适配器

> 状态：教学示例；不是产品模型。基座是第三方权重，许可证以模型页 LICENSE 为准；
> 本卡不预填未复跑的 loss/评测读数。

## 1. 模型是什么

- 基座：`Qwen/Qwen2.5-0.5B` base（不是 Instruct）。
- 适配方式：LoRA（`peft`），默认 `r=8`、`alpha=16`、`dropout=0.05`，
  target modules `q_proj`/`v_proj`；训练脚本见 `train_sft.py`。
- 任务：把商品信息改写成固定格式的标题/卖点/描述/语气文本；不是知识问答，
  不是客服 Agent，不是生产文案系统。
- 输入：`### 指令 / ### 输入 / ### 回答` 教学格式；不是生产 chat template。

| 项 | 值 | 状态 |
|---|---|---|
| 基座 | `Qwen/Qwen2.5-0.5B` base | 已选 |
| 模型页 | <https://huggingface.co/Qwen/Qwen2.5-0.5B> | 已记录 |
| 许可证 | 模型页 Files and versions → `LICENSE` | **待核实名称、链接、日期**；本地 HF 缓存无 LICENSE 文件，写作环境无网络，未编造具体名称 |
| revision | `060db6499f32faf8b98477b0a26969ef7d8b9987` | 已从本机 HF 缓存 `refs/main` 读取（2026-12-15）；模型页对应 commit 请复核 |
| 权重文件 | `model.safetensors` 988,097,824 bytes | 本机缓存实际大小 |

未完成许可证核实前，本卡不声称“可商用”；revision 已固定到本机缓存的 commit。
发布状态：**LICENSE 未核实，暂不发布/不标可商用；不进入 `_quarto-publish.yml` 与 `published.txt`，直到回填许可证名称/链接/日期。**

## 2. 数据

- `docs/case-shiguang.md` §6.16 的合成指令数据；`license=教学示例`；
  无真实用户信息；不复用 §6.15 P2 语料。
- 4 类任务；每 item 每类 1 条主样本；item 级 80/10/10；test 含见过/未见模板。
- 数据卡：`DATA_CARD.md`；计数以 `data/summary.json` 为准。

## 3. 训练配置

- 配置文件：`configs/sft_small.json`；`revision` 固定为 `060db6499f32faf8b98477b0a26969ef7d8b9987`（本机 HF 缓存 `refs/main`，2026-12-15）；正式复现请在模型页复核同一 commit。
- 默认：`max_len=256`、batch 2、grad accum 4、lr 2e-4、epoch 2、warmup 5%、
  cosine、grad clip 1.0、`train_seed=2053`、`early_stop_patience=3`。
- L1 smoke：20 步、batch 1、`max_len` 128；L2 GPU 建议 200–500 步；CPU 降级
  100–200 步，只承诺流程/loss/格式改善，不承诺质量。
- 运行记录：`run.json`/`metrics.csv`/`RUNS.md`；`adapter/` 是 val best，`last/` 是最后一步。

## 4. 评测

- held-out `data/test.jsonl`（4 类；每类 n 见 `summary.json`）；四项自动指标：格式合规、
  事实一致、长度、要点覆盖；人工 1–3 分抽 20–30 条（`EVAL.md`）。
- 对比：base zero-shot、base few-shot（同任务示例）、LoRA；同一 prompt / greedy 解码 /
  `max_new_tokens`；报告 per-task n 与 `template_groups` 的 seen/unseen，不设“提升 X%”硬线。
- 未跑项标“按本机复跑回填/未验证”；不写 benchmark/LLM-as-judge/BLEU/ROUGE。

## 5. 限制

- 0.5B 模型容量有限；合成数据规模小；只验证格式/风格学习，不证明业务效果。
- 不保证事实正确；不保证不编造；不保证跨品类/跨平台泛化。
- 不用于 P1/P3/P4；不碰客服/P4；不用于生产文案。
- QLoRA（L3）只在 GPU 验证路径；Windows 原生 `bitsandbytes` 未验证；
  0.5B 上 QLoRA 显存收益有限，真实收益在更大模型。
- 基座许可证与 revision 见 §1 表；未核实前不声称可复现/可商用；不凭记忆写 `Apache-2.0`。

## 6. 复现

```powershell
python main.py prepare --config configs/sft_small.json
python main.py train --config configs/sft_small.json --max-steps 200
python main.py eval --config configs/sft_small.json --mode base_zero --out-dir runs/sft_small/eval
python main.py eval --config configs/sft_small.json --mode lora --adapter runs/sft_small/adapter --out-dir runs/sft_small/eval
```

- `runs/sft_small/adapter` 是 val 选出的 best（没有 val 时退化为 last）；`last` 是最后一步；`best` 是 best checkpoint。
- 记录：model ID/revision、LICENSE、数据 `summary.json`、config、seed、
  `run.json`（含 `selected_adapter`/`early_stopped`）、`metrics.csv`、adapter 路径、torch/transformers/peft 版本。
- 同机同环境同 seed 可复跑；跨机器/不同 BLAS 只保证趋势，不保证逐位一致。
