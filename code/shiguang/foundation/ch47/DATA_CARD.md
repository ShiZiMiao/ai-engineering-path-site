# 数据卡：第 11 章 P2 小 GPT 教学语料

> 这是一份教学数据卡，不是平台生产数据卡。计数以 `python main.py prepare` 为准；
> 训练/评测读数待调度方实跑。

| 项 | 内容 |
|---|---|
| 名称 | 第 11 章 P2 小 GPT 教学语料 |
| 用途 | 演示 LLM 语料的许可过滤、清洗、精确/近重复去重、切分、tokenizer 训练与 10M 小 GPT 训练 |
| 不适用 | 平台真实商品文本/规模；生产文案；SFT 指令数据（第 48 章另建）；P1/P3 数据；业务结论 |
| 来源 | `code/shiguang/foundation/ch47/corpus.py` 运行时生成，`seed=2041`；三个合成来源（60%/30%/10%），其中 10% 为“许可不明”合成源，用于演示过滤；不真实抓取 |
| 生成脚本 | `code/shiguang/foundation/ch47/corpus.py` + `python main.py prepare --config configs/p2_small.json` |
| 许可 | 数据许可：待确认 / 教学示例；合成数据，无第三方数据许可，无真实个人信息；不写具体许可证名 |
| 字段 | `doc_id`、`source`、`license`、`category`、`condition`、`selling_points`、`title`、`description`、`raw_text`、`near_of`；`selling_points` 与 `near_of`（近重复标记，不进 raw_text）为教学字段 |
| 规模 | 原始 12,000 条；许可过滤后 10,800；清洗后 10,200；精确去重后 9,600；近重复（12.5%）后 8,400；train/val/test = 6,720/840/840 |
| 缺失/重复 | 清洗丢弃 600 条空/短/PII 记录；精确重复 600 条；近重复 1,200 条（阈值 0.9）；去重先于切分 |
| 划分 | 按记录随机切 80/10/10，`seed=2041`；tokenizer 只在 train 上训练；跨 split 精确重叠检查为 0，5-gram 重叠见 `data/stats.json` |
| seed | 生成固定 2041；切分用 `data_seed`（`p2_small=2041`）；训练 seed 由 config 顶层 `seed` 提供，默认 42 |
| 序列 | 一条样本=一条商品记录；超 128 token 截断，不足 pad 到 128；不跨记录拼接；`<bos>`/`<eos>`/`<pad>` |
| 已知偏差 | 模板生成、四类商品、合成分布；不代表真实卖家/商品/成交分布；长描述与短描述的比例是教学设定 |
| 维护 | `python main.py prepare --config configs/p2_small.json` 复跑；计数以 `data/stats.json` 与 `python main.py cards` 为准。`--leaky-split --data-dir data-leaky` 只用于诊断，不是本数据卡对应的正式切分 |

## 字段说明

| 字段 | 类型/取值 | 说明 |
|---|---|---|
| `doc_id` | `P00000`–`P11999` | 记录编号，只作索引 |
| `source` | `campus_notes` / `public_notes` / `unknown_source` | 合成来源；`unknown_source` 用于演示许可过滤 |
| `license` | `synthetic-a` / `synthetic-b` / `unknown` | 教学标签，不是真实许可证 |
| `category` | 数码 / 图书 / 生活用品 / 家具 | 沿用 `docs/case-shiguang.md` §6.1 四类 |
| `condition` | 全新 / 九成新 / 八成新 | 教学成色 |
| `selling_points` | 自由文本 | 两个卖点，教学字段 |
| `title` | 自由文本 | 商品标题草稿 |
| `description` | 自由文本 | 商品描述草稿 |
| `raw_text` | 固定格式 | `品类：…｜成色：…｜卖点：…｜标题：…｜描述：…` |

## 边界

- 不是拾光集市真实商品文本，也不是平台后台导出；不写平台真实规模。
- 不是正式业务数据卡；正式数据卡/模型卡的许可证栏统一“待确认 / 教学示例”。
- 不用于 SFT；第 48 章另建指令数据。
- 训练/评测读数由本机复跑回填；本卡不预填未复跑的 loss/ppl。
