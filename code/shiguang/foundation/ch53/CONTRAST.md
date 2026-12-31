# 第 53 章实验协议（CONTRAST）

> 目的：让“句向量 + 对比学习 + 相似商品检索”的读数可复跑、可反驳。所有数字都是本章合成教学集上的读数，不是平台效果。

## 1. 问题

在 400 条合成商品、100 个商品族上，训练一个字符级双塔，能否比“未训练 mean pooling”和“字符 n-gram 词面基线”更好地把同族挂牌排在前面？按族切分与按条切分的读数差多少？

## 2. 数据与切分

- 生成：`data.py`，`gen_seed=1701`；400 条，100 族，每族 4 条；4 品类各 25 族；80 主商品族 + 20 配件族；20 组易混对。
- 字段：`listing_id`、`family_id`、`title`、`desc`、`category`、`condition`、`is_accessory`、`confusable_with`。
- 模型输入：`title`+`desc` 拼接；`family_id` 只作监督/切分标签；`category`/`condition`/`is_accessory`/`confusable_with` 不作输入。
- 正确切分：`family_split`，`split_seed=1702`；60/20/20 族 = 240/80/80 条；易混对同侧。
- 错误切分：`item_split`，同 seed 派生；每 4 条中可能有同族跨 train/test，用于泄漏对照，不作正式评估。
- val 只用于早停；`train` 不评估 test；`eval` 只跑一次 test；`leak` 是独立诊断，不用于调参。

## 3. 模型与损失

- 编码器：`nn.Embedding(vocab, 64, padding_idx=0)` → mask 后 mean pooling → L2 归一化；字符级词表只用 train 构建。
- 正对：同族不同挂牌；每族 4 条生成 6 个正对。
- 负样本：批内其他正样本；按 `family_id` 屏蔽同族负样本；可选加一个字符 n-gram Jaccard 最高的异族难负样本。
- 损失：InfoNCE，`tau=0.07`；`batch=32` 对；Adam，`lr=1e-3`；30 epoch，val Recall@1 早停（patience=5）。
- 四个 seed：`gen_seed=1701`、`split_seed=1702`、`train_seed=1703`、`baseline_seed=1704`。

## 4. 指标

- **族命中 Recall@k**：前 k 个结果中至少有一个同族商品，这条查询算命中；报告命中查询比例。它是教学口径，不是标准 IR 的“相关项召回比例”。
- **MRR**：第一个同族商品排名的倒数，按查询平均。
- **随机解析基线**：79 个候选、3 个同族正样本；R@1=3/79；R@5=1−C(76,5)/C(79,5)；MRR 按组合数精确计算。
- **词面基线**：字符 n-gram Jaccard，只用标准库；在同一 test 族上对照。
- test 80 条查询；不报显著性、不写“效果更好”。

## 5. 命令与产物

```powershell
python main.py data
python main.py toy
python main.py baseline
python main.py train
python main.py eval
python main.py leak --epochs 10
```

- `data/listings.csv`、`data/summary.json`
- `results/baseline.csv`
- `results/model.pt`、`results/train_log.csv`
- `results/eval.json`、`results/errors.csv`
- `results/leak.csv`
- smoke 输出隔离在 `results/smoke/`，不用于正文表 17.4。

## 6. L3 预训练零样本对照（可选）

- 模型：第 45 章用过的 `ckiplab/bert-tiny-chinese`；model ID/revision 与实际版本**未验证**，复跑时记录在本节与 `RUNS.md`。
- 依赖：`requirements-l3.txt`；L1/L2 与 CI 不安装。该文件不固定 `transformers` 版本（4.57.1 受 PYSEC-2025-217/218 影响），装当前修补版本并在 `RUNS.md` 记录实际版本。
- 方法：`AutoTokenizer` + `AutoModel`，`last_hidden_state` 做 mask 后 mean pooling + L2，再在同一 test 池评估。
- 只作管线对照，不报效果排名；未验证不进验收。

## 7. 不能外推的部分

- 400 条合成商品、字符袋编码器、20 族/80 条 test；不能代表真实平台、真实预训练模型或生产检索。
- 词面基线较弱；训练模型超过它，不等于“语义模型一定更好”。
- `family_id` 是构造标签；真实商品的“同款”边界更模糊，存在假负例。
- 读数对 seed、batch、温度、难负样本策略敏感；本章只做一个教学配置，不做全面调参。
