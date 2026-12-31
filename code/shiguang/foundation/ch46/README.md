# 第 46 章：预训练与 Scaling Law

本目录是《AI 工程之路》第 46 章的示例代码。它用三领域合成
语料、tiny 因果语言模型、scaling 网格、配比对照与 MoE 路由玩具，讲清
“下一 token 预测 → 交叉熵/困惑度 → 规模趋势 → 配比/稀疏/污染”。主线
**CPU-only**，不联网、不需要 GPU/API key。

数据是运行时构造的教学语料：不是拾光集市真实商品/工单，不含真实用户文本、
订单号或个人信息；不新增 `docs/case-shiguang.md` 条目，`DATA_NOTES.md`
不是正式数据卡。正式数据卡/模型卡在第 47 章 P2 建。

## 文件

- `data.py`：三领域（键盘/耳机/不粘锅）合成语料、固定空格 tokenizer、
  train/val/test 切分、leak 模式、n-gram 重叠检查。
- `lm.py`：`TinyLM`（embedding + 正弦位置编码 + pre-LN Transformer 块 +
  LM head）、`lm_loss`、`perplexity`、`train_lm`、`evaluate_lm`、参数量。
- `experiments.py`：scaling 网格与 log-log 拟合、数据配比、污染对照、CSV。
- `moe.py`：4 专家 + top-1 路由玩具、总参数/激活参数、路由计数。
- `main.py`：`inspect`/`train`/`scaling`/`mixture`/`moe`/`contaminate`/`smoke`。
- `practice.py`：必做 TODO 1–8 + L3 TODO 9–12。
- `tests/`：数据切分、loss/perplexity、causal mask、拟合、路由、smoke。
- `make_figures.py`：图 10.1–10.4 的 light/dark SVG 底稿；图 10.5 是正文 Mermaid。
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`、`RUNS.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

若 PowerShell 不允许激活脚本，直接用虚拟环境里的解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` 锁定 `torch` CPU wheel、`pytest`、`ruff`；torch 沿用第 4–9 章的
`2.15.0+cpu` 与 `--extra-index-url`。运行时不联网；没有 API key；不依赖
HuggingFace/第三方注意力库。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang/foundation/ch46/`）下执行。形状、参数量、
> 切分行数是确定的；训练 loss/ppl、耗时、拟合斜率/R² 是机器相关的。命令示例中的
> 未跑项仍为占位；正文表和 `results/` 中的示例读数来自试读，读者复跑可能不同，
> 不是统一验收读数。`results/scaling.csv` 标 `feedback_params_not_a_run`，`params`
> 按当前 config 填（V=76、2 层、d_ff=4d），`val_ppl`/`elapsed_s` 为 `NA`，不是完整
> 运行结果；请跑 `python main.py scaling` 覆盖。`mixture.csv`/`contamination.csv`
> 为同一套试读示例读数。

### `python main.py inspect`

```text
documents=600 tokens=按本机回填 keyboard=... earbud=... cookware=...
train/val/test=600/90/90
vocab=按本机回填 params(d_model=64,layers=2)=按本机回填
example domain=...
tokens=[...]
ids=[...]
inputs=[...]
targets=[...]
```

`train/val/test=600/90/90`：train 是 600 条正常模板文档；val/test 各 90 条
来自 held-out 语料，不在 `documents=600` 里。`tokens`、`vocab`、参数量按本机回填。

### `python main.py train --steps 120`

```text
params=按本机回填 train_tokens=按本机回填
step= 100 train=... val=... ppl=... lr=...
step= 120 train=... val=... ppl=... lr=...
final train=... val=... ppl=...
```

`train_tokens` 是训练语料的 token 数，不是 `steps × batch × seq`；后者是
训练总共读到的 token 数（含重复）。两者都记进 `RUNS.md`。

### `python main.py scaling --sizes 32,64 --steps 120`

```text
d_model  n_layers  params  steps  train_tokens  val_loss  val_ppl  elapsed_s
     32         2  ...     120  ...           ...       ...      ...
     64         2  ...     120  ...           ...       ...      ...
slope=... intercept=... r2=...
wrote results/scaling.csv
```

四个尺寸一起跑用 `--sizes 32,48,64,96`。读数是本章语料/配置下的趋势，
不是论文指数。默认 4 尺寸、300 步的反馈读数（未验证）见正文表 10.4：val loss
4.243/4.596/4.462/5.128（N=30412/64012/109900/238540），`slope=+0.0827`、
`R²≈0.805`，**没有复现负斜率**；不要为了负斜率改 seed/删点。

### `python main.py mixture`

```text
mixture  keyboard_val_loss  earbud_val_loss
...      ...                ...
wrote results/mixture.csv
```

三组配比是 90:10、50:50、10:90（键盘:耳机）；不粘锅权重为 0，只作词表覆盖。
反馈读数（未验证；250 步）见正文表 10.5：没有出现预期交叉（键盘 4.514/4.468/4.549，
耳机 4.614/4.652/4.666）；不要为了交叉改 seed 或手写数据。

### `python main.py moe`

```text
{
  "total_parameters": 16900,
  "active_parameters": 4324,
  ...
  "routing_counts": [...],
  "output_shape": [8, 12, 32],
  "gate_sum_per_token": 1.0
}
total=16900 active=4324 ratio=0.256
```

`16900` / `4324` 是 4 专家、`d_model=32`、`d_ff=64`、top-1 的确定参数账；
top-k gate 已归一化，top-1 时 `gate_sum_per_token=1.0`；
`routing_counts` 随随机初始化/seed 变化，读趋势即可。

### `python main.py contaminate --steps 160`（L3 选做）

```text
condition  val_loss  test_loss  leaked_docs  val_token_3gram_overlap
clean      4.204     4.208      0            0.0000
leak       3.985     3.989      80           0.9209
wrote results/contamination.csv
```

L2 不跑这条命令；L2 只读正文表 10.7 的注入清单（clean 0 条、leak 80 条）
并解释机制。反馈读数（未验证）val 降 0.219、test 也降 0.219；test 与 val 同分布，
不是独立泛化证据。`leak` 的 loss 变低不代表模型变强。

### `python main.py smoke`

```text
smoke PASS vocab=按本机回填 params=按本机回填 val=... ppl=...
```

### 工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_practice.py` 默认跳过 TODO；做完一个 TODO 删掉对应 `skip` 再跑。
未跑项在 `CHECKLIST.md`/`review-record.md` 标“未验证”，不写成通过。

## L1 / L2 / L3

- **L1**：`inspect`、`train --steps 120`、`scaling --sizes 32,64 --steps 120`；
  读输入/目标错位、loss/ppl、一张 log-log 图。
- **L2**：补 `practice.py` 的 loss/perplexity TODO；跑完整 scaling 网格、
  `mixture`、`moe`；读表 10.7 解释污染；工程门。
- **L3（可选）**：2D scaling、tiny MoE 训练、n-gram 去污染、`contaminate`
  演示；不计入 L2 验收。

## 与第 47 章 P2 的关系

本章 TinyLM 是实验装置，不是 P2 代码。第 47 章 P2 在
`code/shiguang/foundation/ch47/` 内独立成文件，不 import 本章 `lm.py`；可以
参考/改写 TinyLM 骨架，但要在 ch11 的 README/review record 说明关系。
P2 会补语料清洗/去重/许可、tokenizer、采样、基础评测与数据卡/模型卡。
