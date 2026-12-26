# 第 10 章代码审查记录（基础·下：预训练与 Scaling Law）

> 状态：**主编审核与读者试读通过；内容冻结**。工程门（ruff/format/compileall/pytest/
> CI）与训练读数待调度方实跑；本文不把静态核对写成运行通过。
> 未跑项标“未验证/待本机回填”。

## 1. 意图

用 CPU 可跑的最小实验讲清：下一 token 预测、交叉熵/困惑度、Scaling Law
小模型复现、数据配比、MoE 路由与数据污染。代码是教学装置，不是 P2 训练
管线；不做 tokenizer 训练、采样、数据卡/模型卡、分布式训练。

## 2. 改动

- 新增 `code/shiguang/foundation/ch46/`：
  `data.py`、`lm.py`、`experiments.py`、`moe.py`、`main.py`、`practice.py`、
  `tests/`、`make_figures.py`、`requirements.txt`、`pyproject.toml`、
  `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`review-record.md`、`RUNS.md`。
- 新增 `book/assets/images/chl10/` 的 4 组 light/dark SVG。
- 新增 `book/foundation-lower/10-pretraining-scaling-law.qmd`。
- 更新 `book/_quarto.yml`（第 9 章后加入本章）、`GLOSSARY.md`、`DEPENDENCIES.md`、`STYLE.md`。
- 未改第 1–9 章正文；未加 `_quarto-publish.yml`/`published.txt`。

## 3. 已运行的命令

- 已执行静态检查：`grep` 统计正文 CJK 8,297；`grep -c '^## '` 为 8
  （7 个编号 + 1 个章末块）；`grep` 检查“显然/易得/众所周知”为空；
  `ls` 核对代码/测试/8 个 SVG。
- 尝试运行 `py -3.12`/`python`/`pytest`/`ruff`：沙箱权限拦截，未产生结果。
- 未运行：`python main.py inspect`/`train`/`scaling`/`mixture`/`moe`/
  `contaminate`/`smoke`；`pytest`；`ruff check`；`ruff format --check`；
  `python -m compileall -q .`；`quarto render`；`make_figures.py`。
- 待调度方本机执行上述命令，并把读数回填 `RUNS.md`、表 10.4 的 ppl/耗时、表 10.7 的 L3 复现读数；README 同步。

## 4. 静态核对

- 数据：三领域运行时生成，按文本去重；train 用正常模板，val/test 用内容级
  held-out 模板（不同语序/连接词），token 3-gram 设计目标为 0（字符级约 52%）；`make_leaky_train`
  只用于污染对照；`n_gram_overlap` 用于检查。
- 模型：`TinyLM` 用 `nn.TransformerEncoderLayer`（pre-LN）与 causal mask；
  不重写注意力内部；`lm_loss` 忽略 `pad_id`；`perplexity=exp(loss)`。
- 训练：固定步数、`AdamW`、`CosineAnnealingLR`、gradient clipping；验证窗口
  固定 seed；`evaluate_lm` 会恢复原 train/eval 状态。
- 实验：`fit_power_law` 用纯 Python log-log 最小二乘；`run_scaling` 固定
  数据/步数/初始化 seed、变 `d_model`/层数，并输出 `elapsed_s`；`run_mixture`
  固定数据 seed/词表/初始化 seed、只变权重；`run_contamination` clean/leak
  共用初始化 seed，只改注入。默认 scaling 读数 `slope=+0.0827`、`R²≈0.805`
  （负结果）；默认 mixture 无交叉，正文按反馈读数（未验证）写。
- MoE：4 专家 + top-1 路由；总参数 16900、激活参数 4324（d_model=32、
  d_ff=64）；不训练、不做质量结论。
- 测试：数据去重/内容级 held-out/词表/leak、causal mask/前向/loss/perplexity/
  sample_batch/训练 smoke、MoE 形状/参数账、拟合/CSV、practice skip。
- 依赖：`requirements.txt` 只锁 torch CPU、pytest、ruff；不引入 numpy/matplotlib。
- 正文：图 10.1–10.4 引用 `../assets/images/chl10/`，图 10.5 为 Mermaid；
  图 10.1 的上下文/正确 token 与生成器一致；表 10.4 的 params 按当前 config 填、loss 按反馈读数，
  ppl/耗时待回填；表 10.7 给出 clean/leak 注入清单与反馈 loss。

## 5. 未验证/风险

- **未跑任何 Python**：模型前向、训练、CSV、SVG 生成均未在本机验证；
  `torch==2.15.0+cpu` 是否与当前 Python 3.12 环境匹配，未验证。
- **数值来源**：正文/RUNS/CSV 的 loss 来自一次试读反馈运行，写作环境未复跑；
  环境/日期/commit 未记录，仅作未验证草稿；mixture/contamination CSV 同源，scaling.csv
  标 `feedback_params_not_a_run`，params 已按当前 config 填，`val_ppl`/`elapsed_s` 为 `NA`。
- **TransformerEncoder 的 mask 语义**：静态按 PyTorch 文档使用 `mask=True`
  表示屏蔽；未实跑验证 causal 行为。若版本差异导致语义变化，测试
  `test_causal_mask_blocks_future` 只测 mask 张量，不测模型输出。
- **训练时间**：6000 条文档、4 个尺寸、300 步在 CPU 上的耗时未测；若过慢，
  用 `--sizes 32,64 --steps 120` 降级，正文已给降级命令。
- **数据规模与重复**：6000 条约 9–10 万 token，300 步 × batch 32 × seq 48
  约 46 万 token，约 5 个 epoch；具体 token 数按 `inspect` 回填。
- **内容级 held-out**：`test_train_and_heldout_have_no_content_overlap` 断言
  train→val token 3-gram / train→test token 5-gram 为 0；未实跑，设计上按不同语序/连接词
  保证，实际以测试结果为准。
- **MoE 参数账**：16900/4324 由代码结构计算；未实跑 `python main.py moe` 验证。
- **图**：提交的 8 个 SVG 已补 `aria-label`；`make_figures.py` 已补拟合区间、
  50:50 提示与专家 2 高亮；未实跑，布局以提交版为准；图 10.2 是趋势示意，
  图 10.3 按反馈读数（未验证）画。
- **论文事实**：Kaplan/Chinchilla/MoE/去重论文的标题、年份、arXiv ID 只做
  人工核对；未联网二次核对。正文不写具体指数与当前榜单。
- **CI**：`.github/workflows/chl10.yml` 已新增；未跑。

## 6. 结论

静态结构、术语、数据边界与任务书一致；代码可读、模块拆分清楚，主编审核与
读者试读已通过。**工程门尚未在写作环境执行**；在调度方跑通
`smoke`/`pytest`/`ruff`/`compileall`/quarto/CI 并回填读数之前，只能写
“内容通过、工程待实跑”，不能写成“工程门已通过”。
