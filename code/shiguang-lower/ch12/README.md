# 第 12 章 SFT 与 PEFT

本目录是《AI 工程之路》基础·下第五部第 12 章的示例代码。它用一份合成商品文案
指令数据走完一次最小 SFT：指令数据构造/过滤/切分 → prompt mask → LoRA →
held-out 评测 → 数据卡/模型卡/运行记录。主训练用 `transformers + peft`；
`lora.py` 的从零实现只作原理与 pytest 单测。

- 数据：`docs/case-shiguang.md` §6.16；新商品池 `G0001`–`G0375`；item 级过滤；
  4 类任务；`example_id` `X0001` 起按过滤后顺序编号；`gen_seed=2051`、
  `split_seed=2052`、`train_seed=2053`；合成、`license=教学示例`，不含真实用户信息。
  具体 items/示例数见 §6.16 与 `summary.json`，README 不重复手写。
- 基座：`Qwen/Qwen2.5-0.5B` base（不是 Instruct）。第 9 章只用过它的 tokenizer；
  本章首次下载全量权重。`configs/sft_small.json` 的 `revision` 固定为
  `060db6499f32faf8b98477b0a26969ef7d8b9987`（本机 HF 缓存 `refs/main`，2026-12-15）；
  许可证/revision 核实状态见 `MODEL_CARD.md` §1 表。
- 算力：L1 CPU smoke；L2 推荐免费 GPU，CPU 可降级 100–200 步；L3 QLoRA 仅 GPU，
  Windows 原生 `bitsandbytes` 未验证，走 WSL/Colab/Linux。

## 文件

- `data.py`：新商品池、4 类任务、item 级过滤、80/10/10 切分、`summary.json`。
- `sft_format.py`：训练/评测共用的 `### 指令 / ### 输入 / ### 回答` 模板。
- `lora.py`：从零 `LoRALinear`、注入、合并、参数量。
- `train_sft.py`：transformers + peft 自定义训练循环；response-only loss。
- `evaluate.py`：base zero-shot / base few-shot / LoRA 三种模式的 held-out 评测。
- `main.py`：`prepare`/`train`/`eval`/`fixed`/`report`/`merge`。
- `tests/`：数据过滤/切分、label mask、LoRA、评测规则。
- `DATA_CARD.md`、`MODEL_CARD.md`、`RUNS.md`、`EVAL.md`、`CHECKLIST.md`、
  `review-record.md`。

## 安装（PowerShell，从本目录开始）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

若不能激活脚本，直接用虚拟环境解释器：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` 锁定 `torch==2.15.0+cpu`、`transformers==5.27.1`、
`peft==0.22.0`（本机 smoke 实际组合）；tokenizers/huggingface_hub/safetensors
由 transformers 解析。注意：第 9 章锁的是 `transformers==4.57.1`，本章按本机
已跑通的 5.27.1 组合；若主编要求册间统一，需另起一轮统一版本。
GPU 额外依赖（`bitsandbytes`，L3 QLoRA）在 `requirements-gpu.txt`；torch 的
CUDA wheel 按本机 CUDA 从 PyTorch 官方 selector 安装，不在文件里写死 CUDA 版本。

## 命令与预期输出

> 以下命令都在本目录执行。数据计数是设计值，以 `data/summary.json` 复跑为准；
> 本写作环境未执行 Python，loss/耗时/生成样例等读数标“按本机复跑回填”。

### `python main.py prepare --smoke`

小样本，快速验证数据管线；写 `data-smoke/`。

```text
raw_items=40 dropped_items=8 kept_items=32
raw_examples=160 kept_examples=128
split_counts={"train": 100, "val": 12, "test": 16}   # 以 summary.json 为准
```

### `python main.py prepare --config configs/sft_small.json`

完整设计值见 `docs/case-shiguang.md` §6.16；实际 `raw_items/kept_items/kept_examples/
split_counts` 以 `summary.json` 为准。正文不手写具体计数。

```text
wrote data/train.jsonl, data/val.jsonl, data/test.jsonl, data/summary.json
```

### `python main.py train --config configs/sft_small.json --smoke`

CPU smoke：20 步、`max_len` 128、batch 1、小样本；写 `runs/smoke/`。
L2 主训练去掉 `--smoke`，GPU 建议 200–500 步；CPU 降级用 `--max-steps 100`。
`early_stop_patience` 默认 3 次 eval 无改善就停；`adapter/` 是 val 选出的 best
（没有 val 时退化为 last），`last/` 是最后一步，`best/` 是 best checkpoint。

```text
trainable=按本机回填 total=按本机回填 ratio=按本机回填
step=... train_loss=按本机复跑回填 lr=...
saved adapter=runs/smoke/adapter selected=best last=runs/smoke/last run=runs/smoke/run.json
```

### `python main.py eval --config configs/sft_small.json --mode base_zero --out-dir runs/sft_small/eval`

三种模式：`base_zero`、`base_few`、`lora`（加 `--adapter runs/sft_small/adapter`）。
`--out-dir` 是父目录，实际写 `<out-dir>/<mode>/eval.json` 与 `samples.jsonl`；
不传时默认 `runs/sft_small/eval/<mode>/`。三种模式不会互相覆盖。
`base_few` 的 2 条示例按 `task_type` 从 train 里取，不混任务。

```text
mode=base_zero n=按 summary.json model=Qwen/Qwen2.5-0.5B revision=060db...
...
template groups:
seen     ...
unseen   ...
```

### `python main.py fixed --config configs/sft_small.json --mode compare --adapter runs/sft_small/adapter`

用 §1 的三条固定 prompt 生成 base/adapter 并排输出，写
`runs/sft_small/fixed/fixed_compare.jsonl`；`--mode base`/`lora` 可只跑一边。
L1 smoke 的 adapter 在 `runs/smoke/adapter`，L2 在 `runs/sft_small/adapter`；必做 3 用 L1 路径。
这是 L1 before/after 的入口，不替代 `test.jsonl` 的正式评测。

### `python main.py report --eval-json runs/sft_small/eval/base_zero/eval.json`

只打印 `eval.json` 的表，不再生成。

### `python main.py merge --config configs/sft_small.json --adapter runs/sft_small/adapter`

加载 base + adapter，`merge_and_unload()`，打印合并后参数量；加 `--out` 才保存
合并权重（约 GB 级，默认不写）。`adapter` 是 val 选出的 best。

## 测试与工程门

```powershell
python -m pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

CI 只跑 `prepare --smoke`、mask/LoRALinear 单测与 ruff/compileall，不下载
0.5B 权重、不跑训练。GPU/L2、QLoRA、Colab 链接未在本机验证时，按
`review-record.md` / `../review-record/chl12.md` 如实标“未验证”。

## 数据边界

- 合成指令数据；不是平台真实商品文本/用户数据；不用于 P1/P3/P4，不碰客服/P4。
- 4 类任务：标题改写、卖点提取、描述压缩、语气改写；语气只允许“更口语/更正式”。
- 输出用固定前缀/逐行文本，不用 JSON；JSON 结构化输出在第 24 章。
- 许可证：数据卡写“教学示例（合成数据，非真实用户）”；基座许可证/revision 见
  `MODEL_CARD.md` §1 表；未核实前不声称可复现/可商用，不凭记忆写具体许可证名。

## L3 QLoRA

QLoRA 需要 GPU 与 `bitsandbytes`：4-bit NF4 + double quantization + paged
optimizer，LoRA adapter 仍用 16-bit。Windows 原生支持未验证；无 GPU 可跳过。
0.5B 上 QLoRA 的显存收益有限，选它是为了走通流程；真实收益在更大模型。
