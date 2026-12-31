# 第 45 章：Tokenizer、Embedding 与 HuggingFace

本目录是《AI 工程之路》第 45 章的示例代码。它用手写 BPE、
随机初始化 `nn.Embedding` 与 HuggingFace 最小闭环，讲清“文本 → token →
id → 向量”的链路。**L1 不下载模型/不访问 Hub**（仍需安装 requirements，含
PyTorch CPU）；L2 的 `compare`/`hf` 首次需要联网下载 tokenizer/小模型，
大小按本机实测回填。

数据是运行时构造的教学数据：不是拾光集市真实商品/工单，不含真实用户
文本、真实订单号或个人信息。型号 K87/K104/TWS-1/TWS-2/MECH-87/MECH-104
是教学虚构编号，与 `docs/case-shiguang.md` §6.8 的 K0001–K0120 listing_id
无关，不对应真实品牌。

## 文件

- `data.py`：400 条合成商品标题 + 240 条工单文本（第 43 章生成器复制，
  标题 seed 909、工单 seed 707、取子集 seed 717；不跨章 import）；固定 token
  计数句子。
- `bpe.py`：经典 BPE：`train`/`count_pairs`/`merge_pair`/`encode`/`decode`；
  `</w>` 词尾标记；同频 pair 按字典序取最小。
- `embedding.py`：只用固定 seed 的随机初始化 `nn.Embedding`，演示查表、
  形状、参数量与余弦；不 import `transformers`、不联网。
- `hf_demo.py`：`AutoTokenizer`/`AutoModel`/`pipeline` 最小闭环；静态/上下文
  向量；模型卡/license 读取。`transformers`/`huggingface_hub` 在函数内 lazy import。
- `main.py`：`bpe`/`encode`/`count`/`embed`/`compare`/`hf`/`smoke` 子命令。
- `practice.py`：必做 TODO 1–8 + L3 TODO 9–12。
- `tests/`：BPE 合并/往返/unk、数据形状、embedding 形状/余弦、HF 网络测试
  （`network` marker，默认跳过）、practice skip。
- `make_figures.py`：图 9.1–9.4 的 light/dark SVG 生成器；图 9.5 是正文 Mermaid。
- `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`。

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

`requirements.txt` 锁定直接 import 的 `transformers`、`huggingface_hub`，以及
会影响 token 化/权重加载的传递依赖 `tokenizers`、`safetensors`；L3 直接用
`tokenizers` 时无需另装。torch 沿用第 44 章的 `2.15.0+cpu` 与 `--extra-index-url`。

## 命令与预期输出

> 以下命令都在本目录（`code/shiguang/foundation/ch45/`）下执行。形状、参数量、
> 字符数、手算合并表是确定的；语料 token 数、模型参数量、余弦、下载大小
> 是机器/模型相关的，按本机读数回填；未跑项标“待调度方实跑”，不编造数值。

### `python main.py bpe`

```text
texts=640 chars=141
vocab=300 merges=155
first merges:
  新 + </w> -> 新</w>
  （后续合并行见命令输出）
sample chars=26 tokens=7
sample tokens=（命令输出）
sample ids=（命令输出）
sample decode='K87 机械键盘 九成新 青轴 箱说全 RGB 背光'
round_trip=640/640
```

`chars=141`、`vocab=300`、`merges=155`、`sample chars=26 tokens=7` 为本机
读数；`sample tokens/ids` 由命令打印，不写死。`round_trip` 应为 640/640。
首行 `新 + </w>` 是全量 640 条语料的第一条合并；表 9.2 的 `盘 + </w>` 是
5 条小语料的手算，两者不是同一组数据。

### `python main.py encode "K87 机械键盘 九成新 青轴 箱说全 RGB 背光"`

```text
text=K87 机械键盘 九成新 青轴 箱说全 RGB 背光
chars=26 chars_nonspace=20
tokens(...)=[...]
ids=[...]
decode='...' round_trip=True
```

`round_trip=True` 是 BPE 在本章单空格语料上的预期结果；多空格/换行不保证。

### `python main.py count`

```text
chars no_space  bpe  text
   26       20      7  K87 机械键盘 九成新 青轴 箱说全 RGB 背光
   73       64     74  The mechanical keyboard is in like-new condition ...
   27       21     28  def add(a, b): return a + b
   11       10     10  ✨九成新✨ 键盘无划痕
```

四行字符/非空格数与 BPE token 数均按本机读数回填。

### `python main.py embed`（离线，不下载）

```text
embedding.weight shape=(12, 8)
params=96
ids shape=(2, 3) vectors shape=(2, 3, 8)
pad row norm=0.0000
cos(2,3)=...
cos(4,5)=...
note: 随机初始化没有语义；...
```

形状与参数量 96 是确定的；余弦按本机 torch 版本回填。

### `python main.py compare`（联网/缓存）

```text
qwen=Qwen/Qwen2.5-0.5B revision=main vocab=...
gpt2=openai-community/gpt2 revision=main vocab=...
chars qwen gpt2  text
...
qwen tokens: [...]
gpt2 tokens: [...]
```

正式记录请把 `--qwen-revision`/`--gpt2-revision` 换成模型页的 commit hash。
`Qwen2.5-0.5B` 只下载 tokenizer，不下载 0.5B 全量权重。

### `python main.py hf --model ckiplab/bert-tiny-chinese --revision <commit>`

```text
== tokenizer + model + static/context ==
model=ckiplab/bert-tiny-chinese revision=...
config: model_type=bert vocab_size=... hidden_size=... layers=...
params=...
len(tokenizer)=... tokenizer.vocab_size=...
static cos(键盘,鼠标)=...
static cos(耳机,不粘锅)=...
context cos(键盘|句1, 键盘|句2)=...
pipeline feature-extraction: batch=... tokens=... hidden=...

== model card + license ==
model=... revision=... license=...
...
```

模型相关读数按本机实测回填；模型卡/许可证以 Hub 页面为准。任一段失败时
`hf` 退出码非 0；看到部分输出不等于全部成功。

### `python main.py smoke`（离线）

```text
smoke PASS vocab=... merges=...
```

## 网络与降级

- L1（`bpe`/`encode`/`count`/`embed`/`smoke`）不需要网络；仍需安装
  requirements（含 PyTorch CPU）。
- L2（`compare`/`hf`）首次需要访问 HuggingFace Hub。正文只写官方 Hub、
  `HF_ENDPOINT` 机制与 `local_files_only`/本地目录加载；不写死镜像域名。
- PowerShell 设置机制（示例值由读者替换；第三方镜像不保证可用）：

```powershell
$env:HF_ENDPOINT = "https://<第三方镜像>"
python main.py compare --qwen-revision <commit> --gpt2-revision <commit>
```

- 已缓存时可离线运行 tokenizer/model 段；模型卡/license 段会跳过
  `model_info` 联网读取，需直接看本地 README/LICENSE：

```powershell
python main.py hf --model ckiplab/bert-tiny-chinese --revision <commit> --local-files-only
```

- 网络测试默认跳过：`python -m pytest -m "not network"`。要跑 HF 测试：
  `$env:RUN_HF_TESTS="1"`，再 `python -m pytest -m network`。

## 数据与边界

- 400 条标题：键盘 300、耳机 60、不粘锅 40；成色/轴体/键数模板参照
  `docs/case-shiguang.md` §6.9，就地生成，不跨章 import。
- 240 条工单：复制第 43 章生成器（seed 707），生成 720 条后按 seed 717 洗牌取
  前 240 条；只使用文本，不复用标签、不跑分类。
- 不设 train/test；BPE 是无监督词表构建，不是模型评测。
- 不新增 `docs/case-shiguang.md` §6.x；`DATA_NOTES.md` 不是正式数据卡。
- 不做句向量、pooling 检索、对比学习、训练/微调；句向量第 53 章，
  ANN/向量库/rerank 第 54 章。

## 图

`python make_figures.py` 会把图 9.1–9.4 写到
`book/assets/images/ch45/`。提交的 SVG 用 light/dark 两版；图 9.5 是正文
Mermaid，不在脚本里。

## 工程门

```powershell
python -m pytest -m "not network"
ruff check .
ruff format --check .
python -m compileall -q .
```

CI 见 `.github/workflows/ch45.yml`，只跑离线测试；HF 部分手动跑，结果写
`review-record/chl09.md` 与 `code/shiguang/foundation/ch45/review-record.md`。
