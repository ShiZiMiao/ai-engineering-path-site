# 第 50 章评测集数据卡

> 教学示例（合成数据，非真实用户）。本数据卡按第 47 章六项（来源、许可证、字段、缺失、生成脚本、seed）再补规模、重复、切分、偏差与不适用。

## 1. 来源

- `code/shiguang/foundation/ch50/evaldata.py` 运行时生成；`source=synthetic`。
- 不真实抓取、不调用外部模型、不下载数据。
- 480 条 outputs 是 `output_seed=2072` 生成的构造输出，**不是任何真实模型的推理结果**。
- 240 条偏好与 40 条双标由合成标注器按隐藏效用生成，不是真实用户偏好。

## 2. 许可证

- `license=教学示例`（本章口径）。
- 无第三方数据许可；无真实个人信息；无真实用户偏好。
- 不写 MIT/Apache/CC 等具体许可证名。
- §6.15/第 47 章写“待确认/教学示例”，本章按“教学示例”；两种口径尚未统一，待主编裁决，本章不把“教学示例”写成全书统一规则，也不把“待确认”当成已废弃。

## 3. 字段

### eval_items.csv（240 行）

`eval_id`、`task_type`、`category`、`condition`、`points`、`noun`、`prompt`、`input_text`、`max_chars`、`min_points`、`reference`

- `eval_id`：`EV0001`–`EV0240`。
- `points`：3 个卖点，用 `|` 分隔。
- `reference`：构造的参考回答，不是真实模型输出。
- 不设 `item_id`、不用 `price`。

### outputs.csv（480 行）

`eval_id`、`system`（`v1`/`v2`）、`output`、`output_seed`

- 每个 `eval_id` 两条；480 = 240 × 2。
- `output` 是模板生成器的构造输出。

### preferences.csv（240 行）

`pair_id`（`PV0001`–`PV0240`）、`eval_id`、`human_choice`（`v1`/`v2`/`tie`）、`labeler`（`A1`）、`double_labeled`（bool）

### double_labels.csv（40 行）

`pair_id`、`eval_id`、`human2_choice`、`labeler`（`A2`）

- 40 条是 preferences 的子集；`double_labeled=true` 只在这 40 行。

### train_pool.csv（2000 行，仅污染演示）

`doc_id`、`text`、`injected_eval_id`

- 前 30 行逐字注入，接着 10 行近重复；其余为无关填充文档。
- 不是训练语料，不代表真实平台数据。

## 4. 缺失值

- `double_labels.csv` 只覆盖 40 条，其余 200 条没有第二标注；这是设计，不是缺失错误。
- `injected_eval_id` 在未注入的文档上为空字符串；这是设计。

## 5. 规模与重复

- 240 items；4 类任务 × 60。
- 480 outputs；240 preferences；40 double labels。
- 2,000 条训练池文档；40 条注入（30 exact + 10 near）；near 的构造是在输入文本中插入空格或标点，不改变商品字段。
- 以 `python main.py all` 与 `data/summary.json` 为准；正文不手写未复跑读数。

## 6. 生成脚本与 seed

- `python main.py data`（或 `all`）。
- `gen_seed=2071`、`output_seed=2072`、`label_seed=2073`、`contam_seed=2074`。
- `output_seed` 只改变 v1/v2 缺陷落到哪些题，不改变缺陷数量；`contam_seed` 只改变哪些题被注入训练池，不改变 30 exact + 10 near 的计数。
- 标签噪声：A1 约 10%，A2 约 20%（设计值；以实际生成结果为准）。
- 置信区间表按全样本率折算 Wilson 区间，不使用额外的抽样 seed。

## 7. 切分

- 本章没有 train/val/test 切分：评测集是固定的一套题，用来比较 v1/v2。
- 污染演示另建 2,000 条合成训练池，不与评测集混用。
- 不能把本章评测集当某个模型的测试集；它没有参与任何训练。

## 8. 偏差

- 合成商品与模板有限，不代表真实品类/文案分布。
- 偏好标签由隐藏效用生成，可能比真实标注更“干净”。
- 40 条双标只用于一致性演示，不代表真实标注团队。
- 检查器只覆盖可核对字段（成色/卖点/数字/长度），不衡量可读性、事实正确性的一般情况。

## 9. 不适用

- 平台真实商品/用户数据；真实模型能力/选型结论；对外跑分/榜单。
- P1/P3/P4/客服；生产文案；品牌调性；真实 LLM-as-judge 评测。
- 与 `docs/case-shiguang.md` §6.15/§6.16/§6.17 互不复用。
