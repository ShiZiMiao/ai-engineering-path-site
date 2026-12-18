# 第 7 章：序列模型与 NLP 核心任务

本目录是《AI 工程之路》基础·下第四部第 7 章的示例代码。它用一套运行时
生成的合成客服工单（物流/质量/退款三分类）串起字符级词表、padding/mask、
手写 RNN cell、LSTM 对照、字符级 NER 与抽取式摘要。主线 **CPU-only**，
不需要 GPU、API key 或联网。

## 文件

- `data.py`：合成工单、意图标签、BIO 实体 span、60/20/20 切分、
  `CharVocab`、`pad_batch`、240 篇摘要文档；
- `model.py`：`ManualRNNEncoder`、`ManualRNNClassifier`、`LSTMClassifier`、
  `RNNTagger`、`manual_rnn_cell`、`masked_mean`；
- `train.py`：分类器/tagger 训练与评估、span micro P/R/F1、长度分桶、
  梯度范数诊断；
- `tasks.py`：BIO 解码、span micro P/R/F1、句子切分、抽取式摘要、
  字符级 LCS 的 ROUGE-L；
- `main.py`：命令行入口；
- `practice.py`：必做 TODO 1、1b、2–7 + L3 TODO 8–9；
- `tests/`：数据、模型、任务指标、训练 smoke、练习 skip；
- `make_figures.py`：图 7.1–7.3 的 light/dark SVG 生成器；图 7.4 是正文
  Mermaid，不在此脚本；
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements.txt` 是唯一安装入口，为复现锁定 CPU wheel 与依赖版本
（`--extra-index-url` 指向 PyTorch 官方 CPU 索引；`pyproject.toml` 不重复
声明 torch）。正文不写死版本；换机器时按
<https://pytorch.org/get-started/locally/> 的官方 selector 核对 CPU wheel。
`2.15.0+cpu` 是本章 requirement 的复现锁定版本，不是所有读者的固定要求。

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

运行时不联网；没有 API key；不依赖 HuggingFace/第三方分词器/第三方
ROUGE 库。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang-lower/ch07/`）下执行；训练读数由
> 主编本机实测回填（vocab=109、RNN 7,523、LSTM 19,379、val 1.0000），
> 换机器/BLAS/版本要重新记录。形状、切分大小是确定的；README 不编造读数。

### `python main.py inspect`

```text
tickets=720  train/val/test=432/144/144
vocab=109  length min/median/max=28/35.0/43
[物流] 订单 SP.... 的机械键盘昨天到货，...。
  spans: ((...), (...), (...))
...
batch ids=(4, T) lengths=(4,) mask=(4, T) labels=(4,)
...
logits=(4, 3)  params=7523
summary sentences: (...)
summary reference: ...
```

形状是确定的：一个 batch 的 `ids/mask` 是 `(B,T)`，`logits` 是 `(B,3)`；
`T` 随 batch 内最长工单变化。

### `python main.py train --model rnn --seed 727`

示意输出（形状/参数量/阈值确定；loss 随机器变化；本轮 best_epoch=7）：

```text
model=rnn  params=7523  vocab=109
use_mask=True  best_epoch=7
epoch= 1  train_loss=...  val_loss=...  val_acc=...  val_macro_f1=...
...
val  loss=...  acc=1.0000  macro_f1=1.0000  n=144
bucket_acc: {'short': 1.0, 'medium': 1.0, 'long': 1.0}
bucket_thresholds: (33, 36)
per_class: ['物流:1.000', '质量:1.000', '退款:1.000']
confusion: [[...], [...], [...]]
```

`python main.py train --model lstm --seed 727` 用同一数据/预算对照，
`params=19379`。当前合成数据上 RNN/LSTM 都饱和到 1.0000；不能拿这张表
说谁更好。`--test` 最后只读一次 test；不加 `--test` 不打印 test。

### `python main.py train --model rnn --no-mask --seed 727`

失败版：mean pooling 把 padding 也算进去。当前合成数据上 masked 与
no-mask 都是 1.0000，训练读数看不出差异；这不能证明 mask 无害，只说明
数据太容易。要看机制，跑 `python main.py mask`：

```text
h_all[0]: [[1.0, 1.0], [3.0, 3.0], [9.0, 9.0]]
mask[0]: [True, True, False]
masked pooled=[2.0, 2.0]  logit=2.0000
no-mask pooled=[4.3333, 4.3333]  logit=4.3333
```

### `python main.py mask`

固定张量诊断：`masked_mean` 只算两个真实位置，no-mask 把 pad 的 `[9,9]`
也算进去；logit 从 2.0000 变 4.3333。`masked_mean` 本身是对的，真正
绕过它的是 `use_mask=False` 分支。

### `python main.py grad --lengths 20,50,100,200`

```text
kind  length  grad_norm
 rnn      20  ...
 rnn      50  ...
...
lstm     200  ...
```

这是 `h_T.sum()` 对初始 `h_0` 的梯度范数诊断，不是模型能力评测，也
不能据此断言“LSTM 一定更好”。

### `python main.py ner --shift 0 --seed 737`

示意输出（best_epoch/P/R 随机器变化；本轮 span F1 已回填）：

```text
params=7719  vocab=109  best_epoch=<日志>  shift=0
...
val  loss=...  token_acc=...  all_O_acc=...  span_F1=1.0000
  per_type: {'ORDER_ID': ..., 'PRODUCT': ..., 'TIME': ...}
```

本轮实测：`--shift 0` val F1=1.0000；`--shift 1` val F1=0.2000；
`--shift 0 --test` test F1=1.0000。`--shift 1` 是标签错位失败版：
训练时把标签整体左移一位，val span F1 明显下降，修复后恢复。失败版与
基线都只看 val；只有最终基线加 `--test` 才读一次 test。`all_O_acc` 是
“全判 O”的 token accuracy 基线，用来提醒 token accuracy 会被大量 O 抬高。

### `python main.py summary --scorer both`

```text
scorer=lead  ROUGE-L P/R/F1=0.1741/0.2904/0.2120
scorer=keyword  ROUGE-L P/R/F1=0.8993/0.9048/0.9015
```

240 篇评测集，`seed=707`；keyword 仍未到 1.0，因为部分请求句没有命中
关键词表。字符级 LCS 的 ROUGE-L 是教学口径，单参考、抽取式上限，不与
论文/工具包数值直接可比。

### `python main.py smoke`

1 epoch 冒烟：loss 有限即 PASS；用于确认数据/形状/训练循环能跑通。

### 工程检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

## 数据与边界

- 合成工单：3 类 × 240 条 = 720 条；60/20/20 分层切分；字符级词表
  只用 train 构建；`SP0001`–`SP0720` 是合成编号。
- 三类意图按“买家最终请求”标注；同一批问题词可出现在不同意图；含
  “不用退款，只想问……”这类否定/转折。
- 实体：`ORDER_ID`、`PRODUCT`、`TIME`；BIO 标注；孤儿 `I-` 按固定规则
  当作 `B-` 处理；pad tag 用 `-100`。
- 摘要：240 篇多句描述，单参考句；lead 取首句，keyword 按请求词/关键词
  打分。
- 不是拾光集市真实工单，不含真实用户文本、真实订单号或个人信息；
  不新增 `docs/case-shiguang.md` §6.x；`DATA_NOTES.md` 不是数据卡。
- 合成数据模板规律强，训练读数饱和到 1.0000，不代表真实业务；mask 的
  训练差异在当前数据上不可观测，用 `mask` 固定张量诊断；test 只读一次。

## 已知未验证项

- 本轮已跑：`pytest` 23 passed / 10 skipped；`ruff check` 与
  `ruff format --check` 通过；`python main.py smoke` PASS；
  `python main.py grad --lengths 20,50,100,200` 已执行（读数见输出）。
- 已回填：训练/摘要/NER 读数由主编本机实测提供。
- `python -m compileall -q .`：2026-12-14 由调度方本机实跑，退出码 0；`ruff check` 与 `ruff format --check` 通过（17 files），`pytest` 全过。CI 与 `quarto render` 仍未跑，标未验证。
