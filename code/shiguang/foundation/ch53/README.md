# 第 53 章 嵌入与对比学习：实验代码

本目录用一个小型字符级双塔，演示“商品文本 → 句向量 → 相似商品检索”的最小闭环。代码是教学实现，不是生产方案。

- 一句商品文本 = `title` + `desc`，字符级切分，`Embedding → masked mean → L2 归一化`。
- 训练目标 = InfoNCE：同族不同挂牌为正对，批内其他商品为负样本，同族负样本按 `family_id` 屏蔽。
- 评估 = 族命中 Recall@1/5 与 MRR；用同一 test 族上的字符 n-gram 词面基线对照。
- 不实现 ANN、向量库、混合检索、rerank；这些是第 54 章。

## 文件

```text
ch17/
├── data.py          # 400 条合成商品 / 100 族 / 4 条每族；gen_seed=1701
├── text.py          # 字符规范化、词表、字符 n-gram、title+desc 拼接
├── encoder.py       # Embedding + masked mean + L2 norm
├── losses.py        # InfoNCE + 同族负样本屏蔽
├── baseline.py      # 随机解析基线 / 未训练 mean pooling / 字符 n-gram 词面基线
├── toy.py           # 6 条文本 / 3 族的 InfoNCE toy
├── train.py         # 训练、验证、早停、保存/加载
├── evaluate.py      # Recall@1/5、MRR、分组、badcase 导出
├── leak.py          # family 级 vs item 级切分对照
├── main.py          # data/demo/baseline/train/eval/leak/all
├── configs/contrast.json
├── tests/
├── results/         # 运行时生成
├── README.md / CONTRAST.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / requirements-l3.txt / pyproject.toml
```

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch53
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py data
python main.py demo
python main.py toy
python main.py baseline
python main.py train --smoke
python main.py eval --smoke
python main.py train
python main.py eval
python main.py leak --epochs 10
python main.py all --smoke
python -m pytest
```

`all --smoke` 用 2 个 epoch，训练/评估与 leak 输出写到 `results/smoke/`；baseline 仍写 `results/`。全量训练写 `results/model.pt`。不要用 smoke 的读数填正文表 17.4。

## 预期输出（结构固定；已实跑的读数用实际值，未跑/旧口径用占位）

`python main.py data`：

```text
listings=400 families=100
train: families=60 listings=240
val: families=20 listings=80
test: families=20 listings=80
train_positive_pairs=360
```

`python main.py demo`（3 条短文本是独立示例，不是 `listings.csv` 的行）：

```text
ids.shape=(3, 24) pooled.shape=(3, 4)
raw_norms=1.085 1.225 0.615
normed_norms=1.000 1.000 1.000
cosine_matrix:
  +1.000 +0.952 +0.889
  +0.952 +1.000 +0.838
  +0.889 +0.838 +1.000
```

`python main.py toy`：

```text
loss_before=0.0153 loss_after=0.0000
pair_similarity_before:
  <6×6 矩阵，按本机回填>
pair_similarity_after:
  <6×6 矩阵，按本机回填>
```

`python main.py baseline`：

```text
method,queries,recall@1,recall@5,mrr
random_analytic,80,0.0380,0.1803,0.1345
untrained_mean_pool,80,0.1750,0.6125,0.3676
lexical_char_bigram,80,0.0625,0.2875,0.1885
```

`python main.py train --smoke`：

```text
epoch=1 loss=<按本机回填> val_recall@1=<按本机回填> val_recall@5=<按本机回填>
epoch=2 loss=<按本机回填> val_recall@1=<按本机回填> val_recall@5=<按本机回填>
best_epoch=<按本机回填>
test: 由 python main.py eval 单独跑一次（train 不评估 test）
```

`python main.py eval`：

```text
test queries=80 no_positive=0 pool=80 recall@1=0.2250 recall@5=0.6625 mrr=0.3921
category=... queries=... no_positive=0 pool=80 recall@1=... recall@5=... mrr=...
kind=main queries=... no_positive=0 pool=80 recall@1=... recall@5=... mrr=...
kind=accessory queries=... no_positive=0 pool=80 recall@1=... recall@5=... mrr=...
errors=<按本机回填> (results/errors.csv)
```

`python main.py leak --epochs 10`（同一 family test 池上的诊断，不是主模型 test）：

```text
model,subset,queries,no_positive,candidate_pool,recall@1,recall@5,mrr
family,all,80,0,80,<按本机回填>,<按本机回填>,<按本机回填>
item,all,80,0,80,<按本机回填>,<按本机回填>,<按本机回填>
family,seen,<按本机回填>,0,80,<按本机回填>,<按本机回填>,<按本机回填>
item,seen,<按本机回填>,0,80,<按本机回填>,<按本机回填>,<按本机回填>
```

旧版 `results/leak.csv` 的 family/item 不是同一 test 池（item 级 44/80 条查询池内无同族正样本），不可比；复跑后覆盖，见 `results/LEAK_NOTE.md`。

`python main.py eval` 还打印按品类与 main/accessory 的分组读数（候选池固定为全部 test），并把全部 top-1 错例写到 `results/errors.csv`，含 `query_category`、`top1_category`、`top1_score`、`correct_best_score`、`correct_rank`。旧文件字段见 `results/ERRORS_NOTE.md`，复跑后覆盖。

## 数据与 seed

- `gen_seed=1701`：400 条商品 / 100 族的生成；4 品类各 25 族；80 主商品族 + 20 配件族；20 组易混对。
- `split_seed=1702`：按族 60/20/20 切分（240/80/80 条）；易混对同侧；item 级泄漏对照另用同一 seed 的派生值。
- `train_seed=1703`：初始化、pair 采样、训练顺序。
- `baseline_seed=1704`：未训练 mean pooling 与 demo 的随机表。
- 四个 seed 在 `docs/case-shiguang.md` §6.21、本 README、`data.py` / `configs/contrast.json` 三处一致。

## L3 可选：预训练零样本对照

只作管线对照，不报效果排名，不进 CI/验收。需要联网下载第 45 章用过的 `ckiplab/bert-tiny-chinese`：

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-l3.txt
```

按 `CONTRAST.md` §6 记录 model ID、revision、许可证与“未验证”。当前 model ID/revision/实际 `transformers` 版本未验证；`requirements-l3.txt` 不固定版本（4.57.1 受 PYSEC-2025-217/218 影响），复跑时装修补版本并记录。正文不写模型名/版本。

## 运行时间与内存

本机实跑时间/内存未记录（未验证）；按 400 条商品、64 维、30 epoch 的规模，CPU 上应在分钟级、内存远小于 1 GB。demo/toy/表 17.4 已有调度方读数；工程门与其余命令待调度方实跑。

## 边界

- 合成教学数据，不是拾光集市真实商品/规模；不用于 P1/P3/P4/客服。
- 模型是字符袋 + 平均池化，不是预训练语义模型；读数只说明本章合成集上的管线行为。
- test 只有 20 族/80 条，不报显著性、不写“效果更好”；不以 loss 下降或单个 Recall 数字当效果结论。
- 不写模型名/版本/榜单/价格；不承诺就业。
