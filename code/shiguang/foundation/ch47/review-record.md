# 第 11 章代码审查记录（P2 小 GPT）

> 状态：**主编审核与读者试读通过；内容冻结；工程门与渲染待调度方实跑**。
> 本写作环境未授予执行权限，未跑项一律标“待调度方实跑/未验证”，不写成通过。

## 1. 意图

用 CPU 可跑的 10M 参数小 GPT，走完 P2 的端到端流程：合成语料生成/许可过滤/
清洗/精确与近重复去重/切分、ByteLevel BPE tokenizer、条件续写训练、采样观察、
loss/ppl/配置对比/过拟合、数据卡/模型卡/运行记录。模型是教学基线，不是生产
文案生成器。

## 2. 改动

- 新增 `code/shiguang/foundation/ch47/`：
  `corpus.py`、`tokenizer.py`、`model.py`、`train.py`、`sample.py`、`evaluate.py`、
  `baseline.py`、`cards.py`、`main.py`、`tests/`、`make_figures.py`、
  `configs/`、`README.md`、`DATA_CARD.md`、`MODEL_CARD.md`、`RUNS.md`、
  `EVAL.md`、`FAILURES.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、
  `pyproject.toml`。
- 不跨章 import；不 import 第 10 章 `lm.py`；模型块按第 8 章结构独立实现。
- 数据是运行时合成语料，不进 Git；`data/`、`runs/`、`*.pt` 在 `.gitignore`。
- 本章练习是运行/分析/对比，没有必须补完的算法 TODO，因此未建 `practice.py`；
  `tests/` 覆盖核心函数与 smoke。
- 新增 `.github/workflows/chl11.yml`：安装/ruff/format/compileall/smoke/pytest；
  不跑完整训练、不联网。

## 3. 已运行命令

- 待调度方实跑：`python main.py smoke`、`python main.py prepare`、
  `python main.py train`、`python main.py eval`、`python main.py sample`、
  `python main.py cards`、`pytest`、`ruff check .`、`ruff format --check .`、
  `python -m compileall -q .`、`quarto render`、`make_figures.py`。
- 已做静态核对：文件结构、函数签名、参数账、数据计数公式、图/表引用、术语边界。
- 已修 ruff 报告：`corpus.py` 删除未使用的 `dirty_public`（F841）；
  `evaluate.py`、`tests/test_sample.py`、`tests/test_tokenizer.py` 收紧 import 后空行（I001）。
  其余 ruff/format 待调度方实跑。
- 待调度方验证：torch/tokenizers 实际 API 行为、训练读数、CPU 耗时、SVG 渲染、
  Mermaid 渲染、CI。

## 4. 静态核对

- 数据：raw 12,000；许可 −1,200；清洗 −600；精确 −600；近重复 −1,200；final 8,400；
  split 6,720/840/840（由 `tests/test_corpus.py` 断言，待 `prepare` 复跑确认）。
  base 记录增加 8 词随机描述尾，近重复阈值 0.9；注入副本带 `near_of`、追加
  6 档不同长度后缀，阈值 0.9/0.95/0.99 会产生不同保留数；只对标记对做字符
  5-gram Jaccard，避免全量 O(n²)。`--leaky-split` 先切分后在各自 split 内去重，
  仅用于 §4 对照，默认 clean 路径不受影响。
- tokenizer：`tokenizers==0.22.1`；ByteLevel BPE；special tokens；词表以
  `get_vocab_size()`/`get_vocab_size(with_added_tokens=True)` 打印；`Tokenizer` 无 `__len__`，
  已移除所有 `len(tokenizer)`。测试/smoke/p2_tiny 的 BPE 词表改为 512（ByteLevel 初字母表
  256 + specials，128/256 不够）。
- 模型：10M 配置；`parameter_breakdown` 计入 MLP 两个 bias，`tests/test_model.py`
  断言 total=10,427,648；causal mask；`lm_loss` 忽略 pad；tied embedding。
- 训练：AdamW、warmup/cosine、grad clip、checkpoint、`run.json`/`metrics.csv`；
  `metrics.csv` 记录 grad_norm；训练 seed 从 config 顶层 `seed` 读取；`run.json`
  记录实际 `command`（含 config/steps/seed/data-dir）。
- 卡片：数据卡/模型卡按表格行检查；模型卡补“引用”；`RUNS.md` 表头含 grad_norm。
- 第 3 轮：tokenizer 改用 `get_vocab_size(with_added_tokens=True)`（无 `len`）；
  base 记录加随机描述尾、近重复阈值 0.9；参数账计入 MLP bias；metrics/run.json
  记录 grad_norm；训练 seed 从 config 顶层读取；run.json 记录实际 command；
  `prepare` 打印 5-gram 重叠；测试断言全量 12,000/8,400 计数。
- 评测：train/val/test loss/ppl、固定 prompt、配置对比、过拟合；不越界到第 14/15 章。
- 卡片：数据卡六项、模型卡六问、许可证 `待确认`；`cards.py` 检查必填项。
- 测试：数据清洗/去重/切分、tokenizer round-trip、模型形状/参数、2 步训练、
  采样确定性、ppl/ngram、卡片必填。

## 5. 未验证/风险

- **Python/工程门待调度方实跑**：模型前向、训练、采样、tokenizer 训练、CSV、卡片检查均未实跑。
- `torch.load(..., weights_only=False)` 与当前 torch 版本的兼容性未验证。
- `tokenizers` 的 ByteLevel BPE 在中文上的 tokens/char、`<unk>` 率未实测；
  正文/表格不得预填读数。
- 10M 参数、约 0.85M 训练位置的 CPU 训练耗时未测；若超 30 分钟，L1 只减步数
  并记录耗时；本章不提供 5M/2M 预设，L2 仍 10M。
- 近重复分桶是教学实现，不是 LSH；不同语料可能漏检/误检，数据卡只报设计值。
- 图 11.1/11.3 是示意/待回填；不在正文写死 loss/ppl。
- 许可证：仓库无 LICENSE；模型卡 `license` 写 `待确认`，不写具体许可证名。
- CLI/训练日志用 `print` 输出预期结果，未接 `logging`；这是教学 CLI 的选择，
  生产化时应换成 logging/结构化日志。

## 6. 结论

结构、数据边界、术语与任务书一致；代码可读、职责拆分清楚；主编与读者试读已通过，
内容冻结。工程门仍待调度方实跑，不能写“工程门已通过”。调度方执行
`smoke`/`pytest`/`ruff`/`compileall`/`quarto render` 并回填读数后，再更新本记录。
