# 数据卡：第 13 章偏好数据（教学示例）

> 状态：合成教学数据；`license=教学示例`；无真实个人信息。
> 登记：`docs/case-shiguang.md` §6.17。
> 生成：`python main.py preferences`；计数以 `summary.json` 为准。

## 1. 来源

- 生成脚本：`code/shiguang/foundation/ch49/preferences.py`。
- `source=synthetic`；不真实抓取、不调用外部模型、不下载数据。
- 商品字段沿用 `docs/case-shiguang.md` §6.16 的命名（品类/成色/卖点/标题/描述），但**不复用** §6.15/§6.16 的文件与 ID。
- 不是平台真实商品/用户偏好；不用于 P1/P3/P4/客服/真实 RLHF。

## 2. 许可证

`license=教学示例`。这是合成数据，不是第三方数据集；数据卡写“教学示例（合成数据，非真实用户）”，不写“待确认”。

## 3. 字段

`data/pairs.jsonl` 每行一个偏好对：

| 字段 | 类型 | 说明 |
|---|---|---|
| `pair_id` | string | `PR0001`–`PR0300` |
| `prompt_id` | string | `PF0001`–`PF0300` |
| `task_type` | string | `title_rewrite` / `selling_points` / `desc_compress` / `tone_rewrite` |
| `prompt` | string | 指令 + 输入（商品字段在文本里） |
| `candidate_a` | string | 候选 A 的完整回答 |
| `candidate_b` | string | 候选 B 的完整回答 |
| `chosen` | string | `a` 或 `b` |
| `source` | string | `synthetic` |
| `license` | string | `教学示例` |
| `split` | string | `train` / `val` / `test` |
| `noise_flipped` | bool | 该行标签是否被 8% 噪声翻转；只可能对 train 为 true |

`data/items.jsonl` 是生成器的内部辅助文件，记录 `prompt_id`、`task_type`、`category`、`condition`、`points`、`noun`、`title`、`prompt`；它不另立数据集，只为 `hacking.py` 复用候选生成。

不设 `item_id`，不用 `price`，不新增品牌/客服字段。

## 4. 缺失

- 没有缺失值；每条 pair 的 `prompt`、两个候选、`chosen`、`split` 都非空。
- 合成数据没有真实用户 ID、订单号、手机号、地址；没有 PII。

## 5. 规模

- 300 条 prompt（`PF0001`–`PF0300`）。
- 每条 prompt 2 个候选 = 600 candidates。
- 300 个偏好对（`PR0001`–`PR0300`）。
- 4 类任务各 75 条（设计值；以 `summary.json` 为准）。

## 6. 重复

- prompt 文本在生成时去重；同一 prompt 只出现一次。
- 候选文本允许模板化重复（例如多个 prompt 都用 `标题：{成色}{名词}，{卖点}` 的形状）；这是教学模板，不是自然语料。
- 数据卡不声称“无近重复”；模板化会带来表面重复，这是本章的已知限制。

## 7. 切分

- 按 `prompt_id` 80/10/10 = 240/30/30 pairs；`split_seed=2062`。
- 同一 prompt 不跨 split；一个 prompt 的两个候选只在同一个 split。
- `train` 用于奖励模型；`val` 用于泛化观察/人工选参，代码未实现早停；`test` 只评一次，并用于 best-of-N 演示。
- 8% 标签翻转只注入 train（设计值约 19/240）；val/test 的 `noise_flipped` 恒为 false。

## 8. seed

- `gen_seed=2061`：prompt/候选生成。
- `split_seed=2062`：按 prompt 切分。
- `train_seed=2063`：bandit/hacking 的运行种子；`train_reward`/`train_dpo` 是全批量确定性训练，不读 seed。
- 噪声 RNG 由 `gen_seed + 2` 派生；split RNG 由 `split_seed` 固定。

## 9. 偏差与已知限制

- 模板生成，分布窄；不代表真实用户偏好。
- 训练分布里“更长/覆盖更多卖点”的候选通常被标为 chosen（构造），奖励模型会学到长度/覆盖度捷径；这是为演示代理指标而做的设计，不声称真实偏好模型一定如此。
- 奖励模型**不看 `fact_ok`**；事实性只用于隐藏效用与评测。
- 8% 标签翻转模拟标注噪声；真实标注噪声可能更高、更结构化。
- 不包含多轮、工具调用、安全/拒答、语言多样性；这些不在本章范围。

## 10. 不适用

- 平台真实商品文本/用户偏好/规模。
- P1 定价、P3 图片理解、P4 客服工单。
- 生产文案、品牌调性、客服口径。
- 真实 RLHF 训练或上线模型评测。

## 11. 维护

```powershell
python main.py preferences
```

复跑后检查 `data/summary.json` 的 counts/splits/`noise_flipped_train`；正文与评测报告只引用复跑结果，不手写未复跑读数。
