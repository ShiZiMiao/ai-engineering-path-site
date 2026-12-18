# 数据卡：基础·下第 12 章 SFT 教学指令数据

> 状态：教学示例；合成数据，非真实用户。计数以 `python main.py prepare` 生成的
> `data/summary.json` 为准；本卡不预填未复跑的读数。

## 1. 来源

- 生成脚本：`data.py`；运行时生成，不抓取平台数据、不调用外部模型。
- `gen_seed=2051`；`split_seed=2052`；训练 seed 由 `configs/sft_small.json` 的
  `seed` 控制（设计值 2053）。
- 商品池：`G0001`–`G0375`；原始 items 与 item 级过滤后的 items 数以 `summary.json` 为准（设计值见 §6.16）。
- 与 `docs/case-shiguang.md` §6.16 一致；不复用 §6.15 的 P2 语料。

## 2. 许可证

- `license=教学示例`；合成数据，无第三方数据许可。
- 数据卡写“教学示例（合成数据，非真实用户）”；许可证栏只写这个口径，不用其他占位。

## 3. 字段

| 字段 | 含义 |
|---|---|
| `example_id` | 过滤后按 `X0001` 起的顺序编号 |
| `task_type` | `title_rewrite` / `selling_points` / `desc_compress` / `tone_rewrite` |
| `template_id` | 模板编号；每类 3–5 个，1–2 个只进 test |
| `item_id` | 商品编号 `G0001`–`G0375`；同一 item 的 4 条任务同 split |
| `instruction` | 指令文本 |
| `input` | 商品信息或原句 |
| `response` | 固定前缀/逐行文本回答 |
| `source` | `synthetic` |
| `license` | `教学示例` |
| `split` | `train` / `val` / `test` |

## 4. 缺失

- 设计上无字段缺失；`response` 为空/过短、`input` 缺字段的样本在 item 级过滤中
  整条剔除。
- 注入的 PII 占位（手机号/小区）会被过滤；最终数据不含真实个人信息。

## 5. 生成脚本与可复现

```powershell
python main.py prepare --config configs/sft_small.json
python main.py prepare --smoke
```

- 完整设计值见 `docs/case-shiguang.md` §6.16；实际 `raw_items/kept_items/
  kept_examples/split_counts` 以 `summary.json` 为准，本文不重复手写。
- 小样本：40 items/160 条 → 32 items/128 条；split 以 `summary.json` 为准。
- `summary.json` 记录 `defect_counts`、`drop_reasons`、`template_counts`、
  `split_counts`、`task_counts` 与三个 seed。

## 6. 规模、重复、切分与偏差

- 规模：以 `summary.json` 的 `kept_items`/`kept_examples` 为准；正文不手写。
- 重复：所有 item 都查精确/近重复（参照已保留样本），不是只查注入缺陷；
  近重复用字符 3-gram Jaccard（阈值 0.9）；实际剔除数看 `drop_reasons`。
- 切分：先按 item 分组，再 80/10/10；同一 item 的 4 条任务不跨 split。
- 模板：每类 3–5 个；test 同时含 train/val 见过的模板与只进 test 的模板，
  报告时分开。
- 偏差：品类/成色/卖点来自有限合成词表，不代表平台真实分布；性别、年龄、
  地域等真实人群属性不涉及。
- 不适用：平台真实商品/用户数据；客服回复/P4 工单 Agent；P1/P3 数据；
  生产文案；品牌调性；JSON 结构化输出。

## 7. 维护

- 改生成逻辑后必须重跑 `prepare`，更新 `summary.json` 与本卡；
- 不要把 `data/`、`data-smoke/` 提交到 Git；
- 与 `docs/case-shiguang.md` §6.16 冲突时，以案例圣经为准，先改案例圣经。
