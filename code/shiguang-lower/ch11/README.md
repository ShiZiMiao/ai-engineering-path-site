# 第 11 章 P2 小 GPT

本目录是《AI 工程之路》基础·下第五部第 11 章的示例代码。它用合成商品语料
走完 P2：许可过滤 → 清洗 → 精确/近重复去重 → 80/10/10 切分 → ByteLevel BPE
→ 10M decoder-only GPT → 采样 → loss/ppl/配置对比/过拟合 → 数据卡/模型卡/
运行记录。主线 **CPU-only**，L1/L2 不联网、不需要 GPU/API key。

数据是运行时构造的教学语料，不是拾光集市真实商品文本，不含真实用户信息；
正式数据卡/模型卡在本目录。模型是教学基线，不是生产文案生成器。

## 文件

- `corpus.py`：合成语料、许可过滤、清洗、精确/近重复去重、切分。
- `tokenizer.py`：`tokenizers` ByteLevel BPE、special tokens、128 截断/pad。
- `model.py`：GPTBlock/GPT、参数量、causal mask、lm_loss。
- `train.py`：训练循环、评估、checkpoint、`run.json`/`metrics.csv`。
- `sample.py`：greedy/temperature/top-k。
- `evaluate.py`：loss/ppl、固定 prompt、配置对比。
- `baseline.py`：同 tokenizer bigram/trigram 加一平滑基线。
- `cards.py`：数据卡/模型卡/运行记录必填项检查。
- `main.py`：`prepare`/`tokenize`/`train`/`eval`/`sample`/`compare`/`baseline`/`cards`/`smoke`。
- `tests/`：清洗/去重/切分、tokenizer、模型、2 步训练、采样、ppl、卡片。
- `make_figures.py`：图 11.1–11.4 的 light/dark SVG 底稿；图 11.5 是正文 Mermaid。
- `DATA_CARD.md`、`MODEL_CARD.md`、`RUNS.md`、`EVAL.md`、`FAILURES.md`、
  `CHECKLIST.md`、`review-record.md`。

第 10 章的 `TinyLM` 是预训练/Scaling 的实验装置；本章**不 import** 第 10 章
`lm.py`，模型块按第 8 章结构独立实现，便于单独复现 P2。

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

`requirements.txt` 锁定 CPU torch、`tokenizers==0.22.1`、pytest、ruff；不依赖
HuggingFace `transformers`（L3 开源对比另装）。

## 命令与预期输出

> 以下命令都在本目录执行。计数、参数量、tokens/char 是设计值或本机复跑值；
> 本写作环境未执行 Python，未跑项以“未跑/未验证”标注。读者复跑可能不同。

### `python main.py prepare --config configs/p2_small.json`

```text
mode=clean exact_overlap=0 5gram_train_val=... 5gram_train_test=...
raw=12000 license_dropped=1200 clean_dropped=600 exact_dropped=600 near_dropped=1200 final=8400
train/val/test=6720/840/840
vocab=按本机回填 get_vocab_size=按本机回填 vocab_with_added=按本机回填 params=按本机回填
tokens_per_char=按本机回填 unk_rate=按本机回填
```

生成 `data/raw.jsonl`、`data/clean.jsonl`、`data/train|val|test.jsonl`、
`data/tokenizer.json`、`data/train|val|test.pt`、`data/stats.json`。
`data/` 不进 Git。`--leaky-split` 只用于 §4 的对照诊断：

```powershell
python main.py prepare --config configs/p2_small.json --data-dir data-leaky --leaky-split
python main.py train --config configs/p2_small.json --data-dir data-leaky --run-dir runs-leaky
```

### `python main.py train --config configs/p2_small.json --steps 150`

L1 小步训练；L2 用 `--steps 600`。输出 `runs/<run_id>/model.pt`、
`metrics.csv`、`run.json`。

### `python main.py eval --run runs/<run_id> [--include-test]`

默认只算 train/val；最终报告加 `--include-test` 才算一次 test。输出 loss/ppl、
overfit gap、5 个固定 prompt 的样例；写 `eval.json`、`samples.jsonl`。

### `python main.py sample --run runs/<run_id> --prompt "品类：数码｜成色：九成新｜卖点：青轴、箱说全｜标题：" [--out runs/<run_id>/samples.jsonl]`

打印生成文本；`--temperature 0` 为贪心，`--top-k` 控制截断；`--out` 追加写入 JSONL。

### `python main.py baseline --config configs/p2_small.json`

打印同 tokenizer 的 bigram/trigram ppl；不要拿它和不同 tokenizer 的 ppl 直接比。

### `python main.py cards` / `python main.py smoke`

前者检查三张卡必填项；后者用 240 条小语料跑 2 步训练，确认端到端可跑。

## 数据边界

- 合成语料；`seed=2041`；三个合成来源 60%/30%/10%，其中 10% “许可不明”源被过滤。
- 一条样本=一条商品记录；128 token 截断/pad；不跨记录拼接。
- 不是平台真实商品文本/规模；不用于 SFT/P1/P3；不写业务结论。
- 许可证：模型卡 `license` 字段 `待确认`；备注“教学示例；复用前请向作者确认；
  仓库暂无开源许可证”；code/data/model 三栏统一“待确认 / 教学示例”。

## L3 开源对比

L3 可选：同 5–10 个固定 prompt，记录开源模型的 model ID/revision/license/大小/
命令，做定性比较，明确“不是公平 benchmark”。找不到可下载、许可证清楚、CPU
可跑的中文小模型就不点名，只保留协议。该部分需联网，未跑标“未验证”。
