# 评测报告模板（EVAL）

> 只填实际跑出的读数；未跑写“未跑/按本机复跑回填”。不写 benchmark/LLM-as-judge/
> BLEU/ROUGE 门槛；不设“提升 X%”硬线。

## 1. 运行信息

| 项 | 值 |
|---|---|
| 日期 | 按本机填写 |
| 模式 | base_zero / base_few / lora |
| model_id / revision | `Qwen/Qwen2.5-0.5B` / 按模型页 commit 填写 |
| adapter | `runs/sft_small/adapter`（val 选出的 best）或“无” |
| 数据 | `data/test.jsonl`（4 类；每类 n 见 `summary.json`） |
| 输出 | `runs/sft_small/eval/<mode>/eval.json`、`samples.jsonl` |
| decoding | greedy；`max_new_tokens=64`；同一 prompt |
| 命令 | 按实际命令填写 |

## 2. 指标定义

| 指标 | 规则 |
|---|---|
| 格式合规 | 回答以任务固定前缀开头；`标题：`/`卖点：`/`描述：`/`改写：` |
| 事实一致 | 不出现输入没有的成色/品类/商品名词/卖点/数字；标题/描述/语气必须保留输入成色（缺成色即 fact=false）；指令里的 20/60/3 等数字不算输入外；规则只覆盖词表字段，不是完整事实检查 |
| 长度 | 标题 ≤20 字；描述/语气 ≤60 字；卖点 ≥3 条 |
| 要点覆盖 | 标题/描述 ≥1 个卖点；卖点 ≥2 个卖点 |
| 人工分 | 1–3 分；3=格式/事实/长度/可读都好，2=一项小问题，1=明显错误 |

## 3. 自动指标（LoRA，本机实跑，n=120）

| task | n | format | fact | length | coverage | all |
|---|---:|---:|---:|---:|---:|---:|
| desc_compress | 30 | 1.0000 | 0.9000 | 1.0000 | 0.9000 | 0.9000 |
| selling_points | 30 | 1.0000 | 1.0000 | 1.0000 | 0.8000 | 0.8000 |
| title_rewrite | 30 | 1.0000 | 0.8667 | 1.0000 | 0.8667 | 0.8667 |
| tone_rewrite | 30 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| overall | 120 | 1.0000 | 0.9417 | 1.0000 | 0.8917 | 0.8917 |

## 4. 对比

| 模式 | format | fact | length | coverage | all | 备注 |
|---|---:|---:|---:|---:|---:|---|
| base_zero | 0.0000 | 0.7333 | 0.7417 | 0.9000 | 0.0000 | 无示例，直接问 |
| base_few | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 同任务 2 条 train 示例 |
| lora | 1.0000 | 0.9417 | 1.0000 | 0.8917 | 0.8917 | adapter（val best） |

## 5. 泄漏与模板

- train/test 精确重复检查：**item_id 切分互斥，但 response 文本有重复**。本机实测：test 120 条中有 39 条的 response 字符串在 train 里出现过（32.5%）。原因是合成模板复用，不是 item 泄漏；解释分数时要按「文本级重复」打折。
- 模板分组（`eval.json` 的 `template_groups`）：

| group | n | format | fact | length | coverage | all |
|---|---:|---:|---:|---:|---:|---:|
| seen | 60 | 1.0000 | 0.9500 | 1.0000 | 0.9333 | 0.9333 |
| unseen | 60 | 1.0000 | 0.9333 | 1.0000 | 0.8500 | 0.8500 |

- `samples.jsonl` 每条含 `template_id` 与 `template_group`；报告里列出哪些模板只进 test。

## 6. 人工抽检（20–30 条）

从 `samples.jsonl` 固定抽样（例如每类 6 条），先定 rubric，再看输出并打分；
不挑“最好看的”。记录：样本 ID、任务、输出、1–3 分、问题类型（格式/事实/长度/可读）。

## 7. 失败类型与结论边界

- 失败类型：`samples.jsonl` 的 `fail_reasons` 字段；本次 lora 评测未记录该字段，失败类型未统计（未跑）。
- 结论边界：只在这个基座、这份数据、这个 decoding 下成立；不推广到平台真实数据，
  不声称业务提升；评测可信度/污染/置信区间见第 14 章。
