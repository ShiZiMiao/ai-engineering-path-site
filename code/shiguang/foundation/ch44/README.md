# 第 44 章：Attention 与 Transformer

本目录是《AI 工程之路》第 44 章的示例代码。它用手写的缩放
点积注意力、多头、位置编码与 pre-LN 块，在同一套合成工单上训练一个
Transformer 三分类器。主线 **CPU-only**，不需要 GPU、API key 或联网。

数据生成逻辑与第 43 章同源：同一套模板、`seed=707/717`、720 条三类工单。
这样可以和第 43 章的 RNN 面对同一任务；但第 43 章没有记录耗时，本章也不做
速度对比，只对照参数量与 val 读数。

## 文件

- `data.py`：合成工单、字符级词表、padding/mask、置换工具；
- `attention.py`：`scaled_dot_product_attention`、`MultiHeadSelfAttention`、
  正弦位置编码、causal/padding mask；
- `model.py`：`TransformerBlock`（pre-LN）与 `TransformerClassifier`；
- `train.py`：训练/评估、accuracy、macro-F1、混淆矩阵、长度分桶；
- `main.py`：命令行入口；
- `practice.py`：必做 TODO 1–7 + L3 TODO 8–10；
- `tests/`：固定张量数学、形状/参数量、位置、causal、训练 smoke、练习 skip；
- `make_figures.py`：图 8.1–8.4 的 light/dark SVG 生成器；图 8.5 是正文 Mermaid；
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

运行时不联网；没有 API key；不依赖 HuggingFace/第三方注意力库。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang/foundation/ch44/`）下执行。形状、参数量、
> 数据统计是确定的；训练读数是机器相关的，本轮没有在沙箱中执行，正文和
> 本文件都用“按本机复跑回填”占位，不编造数值。

### `python main.py inspect`

```text
tickets=720  train/val/test=432/144/144
vocab=109  length min/median/max=28/35.0/43
batch ids=(4, T) lengths=(4,) mask=(4,) labels=(4,)
x=(4, T, 64)  q=(4, 4, T, 16)
params=106755  pe=(64, 64)
```

`T` 随 batch 内最长工单变化；`q` 的形状是 `(B, heads, T, d_head)`，
`d_head=64/4=16`。

### `python main.py attention`

固定 2×2 例子（`Q=K=[[1,0],[0,1]]`、`V=[[1,2],[3,4]]`、`d_k=2`）：

```text
scale=True
weights=[[0.6698, 0.3302], [0.3302, 0.6698]]
output=[[1.6605, 2.6605], [2.3395, 3.3395]]
row_sums=[1.0000, 1.0000]
```

`--no-scale` 时权重更尖，约为 `[[0.7311, 0.2689], [0.2689, 0.7311]]`。
真实 batch 会打印第一层的权重切片、行和与被 mask 位置的最大权重（应为 0）。

### `python main.py heads --n-heads 1,2,4`

```text
heads=1 params=256 out=(2, 5, 8) weights=(2, 1, 5, 5)
heads=2 params=256 out=(2, 5, 8) weights=(2, 2, 5, 5)
heads=4 params=256 out=(2, 5, 8) weights=(2, 4, 5, 5)
```

头数改变 `d_head` 与权重矩阵形状，不改变总参数量。

### `python main.py position`

```text
permutation test (max |logit diff|):
  without PE: 0.000000
  with PE:    0.xxxxxx
```

没有位置编码时，打乱真实 token 后 logits 不变（模型无法利用顺序，接近无序集合）；加位置
编码后差异大于 0。具体数值随初始化/版本变化，读趋势即可。

### `python main.py causal`

```text
causal mask: prefix output diff=0.00000000
bidirectional: prefix output diff=0.xxxxxxx
```

causal 下改最后一个 token 的 id，前缀输出不变；双向注意力下前缀会变。

### `python main.py cost --lengths 32,64,128,256`

```text
batch_size=8  d_model 只影响每元素的计算量，不改变矩阵元素数
T=32   scores=    8192  relative=1.0x
T=64   scores=   32768  relative=4.0x
T=128  scores=  131072  relative=16.0x
T=256  scores=  524288  relative=64.0x
```

### `python main.py train --seed 727`

```text
config: d_model=64 heads=4 layers=2 d_ff=256 dropout=0.1 max_len=64
data: tickets=720 train/val/test=432/144/144 vocab=109
params=106755  use_pos=True use_scale=True
epoch= 1  train_loss=...  val_loss=...  val_acc=...  val_macro_f1=...
...
best_epoch=...
val loss=... acc=... macro_f1=... n=144
```

`...` 是机器相关读数，按本机复跑回填。`--test` 只在最后加一次；不加就不
打印 test。`--no-pos`、`--no-scale` 是诊断开关，不是推荐配置。

### `python main.py smoke`

```text
smoke PASS  loss=...
```

一个 batch 的前向/反向；loss 或梯度出现 `inf/nan` 时退出码非 0。

## 数据与边界

- 720 条合成工单，3 类，按意图 60/20/20 切 432/144/144；字符级词表 109。
- 生成器复制自第 43 章（`seed=707/717`），不跨章 import；第 43 章若改生成器，
  本章要同步。
- 不是拾光集市真实工单/平台数据；不含真实用户文本、订单号或个人信息；
  不新增 `docs/case-shiguang.md` §6.x，`DATA_NOTES.md` 不是正式数据卡。
- 合成模板规律强，模型可能靠请求短语/位置取巧；高准确率不能推广到真实业务。
- 本章不训练语言模型；causal 测试只验证 mask，BERT/GPT 的预训练在后面的章。

## 图

`python make_figures.py` 会把图 8.1–8.4 写到
`book/assets/images/ch44/`。提交的 SVG 用 light/dark 两版；图 8.5 是正文
Mermaid，不在脚本里。

## 工程门

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

这些命令与 CI 待调度方实跑；结果以 `CHECKLIST.md` 与 `review-record.md` 为准。
CI 见 `.github/workflows/ch44.yml`，待调度方实跑。
