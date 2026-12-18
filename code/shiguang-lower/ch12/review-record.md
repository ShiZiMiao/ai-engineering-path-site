# 第 12 章代码审查记录（内容冻结）

> 状态：**主编审核与读者试读均通过，内容冻结**；工程门（ruff/format/compileall/pytest/quarto/CI）**待调度方实跑**。未跑项写“未验证”，不写成通过。
> 顶层审查记录：`review-record/chl12.md`。

## 1. 意图

用一份合成商品文案指令数据，走完最小 SFT/LoRA 闭环：
`data.py` 生成/过滤/切分 → `sft_format.py` 统一模板 → `train_sft.py` 做
response-only labels + `peft` LoRA 训练 → `evaluate.py` 做 held-out 四项指标
→ `main.py` 串命令。`lora.py` 的从零实现只作原理与 pytest，不参与主训练。

## 2. 改动摘要

- 新增 `data.py`、`sft_format.py`、`lora.py`、`train_sft.py`、`evaluate.py`、`main.py`。
- 新增 `configs/sft_small.json`、`requirements.txt`、`requirements-gpu.txt`、`pyproject.toml`、`.gitignore`。
- 新增 `tests/test_data.py`、`test_labels.py`、`test_lora.py`、`test_eval.py`。
- 新增 `README.md`、`DATA_CARD.md`、`MODEL_CARD.md`、`RUNS.md`、`EVAL.md`、`CHECKLIST.md`、本记录。
- 新增 `.github/workflows/chl12.yml`（只触发本章代码路径；CI 不下载 0.5B）。

## 3. 我跑了什么

- 发现 `runs/smoke/` 的 2026-12-15 00:07 旧版 artifact：trainable=540,672、total=494,573,440、20 步、best_val_loss=1.196357、24.26s；它用修改前数据/代码、`revision=main`、transformers 5.27.1/peft 0.22.0，只作“训练循环可跑”的证据，不作为本轮通过。
- 本写作环境未授予 Python/pytest/ruff/compileall 执行权限；以下命令**未运行**：
  - `python main.py prepare --smoke`
  - `python main.py train --config configs/sft_small.json --smoke`
  - `python -m pytest`
  - `ruff check .` / `ruff format --check .` / `python -m compileall -q .`
- 已做静态核对：路径/字段名/函数名/表格/图文件名/cross-ref/forbidden words。
- 未跑项不写“通过”；需要调度方或主编复跑。

## 4. 我查了什么

- **正确性**：
  - `build_labels`：prompt 全 `-100`；response + eos 计入；截断保留 eos；prompt 占满 `max_len` 抛错。
  - `collate_batch`：labels pad 为 `-100`，attention pad 为 0。
  - `LoRALinear`：`B=0` 时输出等于原层；merge 前后 `allclose`；base 冻结。
  - `data.py`：item 级过滤；同一 item 4 条任务同 split；模板 holdout；PII/编造/长度/前缀检查。
  - `evaluate.py`：四项指标只查可核对字段；`test` 只评一次；per-task n。
- **边界**：
  - 数据生成不下载模型、不联网；主训练才下载 Qwen base。
  - `revision` 已固定为 `060db6499f32faf8b98477b0a26969ef7d8b9987`（本机 HF 缓存）；LICENSE 待联网核实。
  - QLoRA 只写 GPU 路径；Windows 原生 `bitsandbytes` 未验证。
  - `requirements.txt` 锁 `transformers==5.27.1`、`peft==0.22.0`（本机 smoke 实际组合）；与第 9 章 4.57.1 分叉待主编确认。
- **安全/隐私**：合成数据；无真实 PII；不提交 `data/`、`runs/`、权重/adapter。
- **性能**：0.5B 全参不跑；LoRA smoke 20 步；L2 GPU 200–500 步；CPU 降级 100–200 步。

## 5. 发现与处理

| 发现 | 处理 |
|---|---|
| 初版 `train_from_config` 有一行 `if False else` 的临时写法 | 已改成普通列表推导 |
| `metrics.csv` 的 val 行曾把 train_loss 写成 0.0 | 改为空字符串，避免误读 |
| `data.py` 初版精确/近重复源可能带其他缺陷 | 改为以 clean source 为参照，确保重复检测真的被触发 |
| `tone_polite` 名不副实 | 改为 `tone_rewrite`，与“更口语/更正式”一致 |
| 表格编号与出现顺序不一致 | 重排为 12.1 数据漏斗、12.2 指标、12.3 结果、12.4 方法、12.5 成本 |

## 6. 残余风险

- `transformers==5.27.1` + `peft==0.22.0` 是本机旧 smoke 实际组合；当前代码/数据改动后未复跑，需按 requirements 再跑一次。
- Qwen2.5-0.5B base 的 tokenizer 是否总有 `pad_token`、`eos_token_id` 未实测；代码已做显式设置与检查。
- 0.5B 在 CPU 上的实际速度/内存未实测；smoke 20 步可能仍需数分钟。
- 生成数据的设计计数（375/300/1,500/1,200/960/120/120）未跑 `prepare` 验证；以 `summary.json` 为准；正文不手写这些数字。
- 评测指标是规则近似，不声称通用事实正确；人工分未做一致性检验。
- CI 未跑；`prepare --smoke` 需要 `data.py` 在 CI 环境可运行（仅标准库）。
- 未提交/未推送；发布配置与 `published.txt` 未加本章。

## 7. 第 1 轮修改（2026-12-15）

- `evaluate.py`：`check_fact` 增加 `instruction_text`，允许指令内数字；`title/desc/selling/tone` 的卖点都要求来自输入；`evaluate_records` 增加 `seen_templates` 与 `template_groups`；`evaluate_from_config` 按 `task_type` 取 few-shot、按 `<out-dir>/<mode>/` 输出、传 train 模板集。
- `train_sft.py`：增加 `early_stop_patience`；保存 `best`/`last`，`adapter` 复制 best（无 val 退化为 last）；`run.json` 记 `selected_adapter`/`early_stopped`。
- `data.py`：卖点按具体商品给；语气题带真实成色；颜色/用途细节降低自然重复；去重改为全 item、参照已保留样本；`G0001` 保持干净作参照。
- `tests/test_eval.py`：补指令数字、desc 编造卖点、template_groups 测试；`tests/test_data.py` 补自然重复过滤测试。
- 文档：`MODEL_CARD.md` 补许可证/revision 状态表；`README`/`EVAL`/`RUNS`/`CHECKLIST` 更新 eval 子目录、best/last、同任务 few-shot、template_groups。
- 仍未实跑；工程门交调度方。基座 revision 已固定 `060db...`，LICENSE 无网络无法核实，未编造具体值。

## 8. 第 3 轮修改（2026-12-15）

- `data.py`：唯一 detail/title_detail（400 组合）；标题始终保留成色；去重全 item 化并输出 `cross_split_exact`/`final_exact_duplicates`；test 模板 04/05 交替；注入重复先查重再查长度；schema/成色检查。
- `evaluate.py`：`check_fact` 补商品名词/成色（含“很新”反例）；seen 模板合并 train+val；新增 `fixed` 固定 prompt 输出；日志改 `logging`。
- `train_sft.py`：空 val 用 `choose_adapter` 退 last；训练日志改 `logging`。
- `main.py`：`eval --mode lora` 强制 adapter；新增 `fixed`；logging 配置。
- `requirements.txt`：锁 `transformers==5.27.1` + `peft==0.22.0`（旧 smoke 实际组合）；与第 9 章 4.57.1 分叉待主编确认。
- 测试：动态计数、跨 split 重复、标题成色、模板 04/05、近重复、schema、空 val、noun/成色事实检查。
- 文档：MODEL_CARD/DATA_CARD/README/RUNS/EVAL/CHECKLIST 同步；正文补 NF4/双量化/分页优化器/Adapter/Prefix/Prompt 定义、fig-cap/@fig、案例节引用、base_zero 措辞、fixed 命令，并压正文约 53 字。

## 9. 第 4 轮修改（2026-12-15）

- `tests/test_eval.py`：input 补“；原标题：机械键盘”；template_groups 断言 seen/unseen `all=1.0`。
- 正文 §5 check_fact 片段同步 ALL_NOUNS/成色；§2 过滤说明、表 12.2、EVAL 补 schema/成色规则。
- §4/README/CHECKLIST 补 L1 `fixed --adapter runs/smoke/adapter`；README 文件列表补 `fixed`。
- 代码行为无新增改动；工程门仍待调度方实跑。



