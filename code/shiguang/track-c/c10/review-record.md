# C10 AI 生成代码审查记录（review-record）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。`cost` 是 `estimated` 纸面估算；`sft`/`dpo`/`grpo` 是 toy 模型/策略；`hack`/`safety` 基于构造数据。

## 1. 意图与改动范围

- 新建 `code/shiguang/track-c/c10/`：`cost.py`、`sft_audit.py`、`pref.py`、`hacking.py`、`safety.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`、`tests/test_c10.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新建 `book/track-c/10-finetune-alignment.qmd`。
- 新建 `book/track-c/assets/images/c10/` 下 2 对浅/深 SVG。
- 追加 `book/track-c/_quarto.yml` 的 `chapters`（只本章，供本地预览）。
- 更新 `GLOSSARY.md`：补 C10 术语条目与口径注记。
- 未改任务书、其他章、`book/common/`、主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、定稿文档、GPU 资源表。

## 2. 跑过什么 / 未跑什么

- **本回合未实跑**：沙箱拒绝执行 `python`/`pytest`/`ruff`/`quarto` 命令；因此所有运行输出以“按本机复读数回填”方式处理，`RUNS.md` 对应行写“待实跑回填”。
- **已做（静态核对）**：
  - 人工推导夹具与代码数值：`method_cost_ok` 的 LoRA 可训练参数 4,194,304、比例约 0.0006；`method_cost_bad` 的 rank 512 比例约 0.038、总估算约 23.2 GB 超 16 GB 预算；`sft_exp_bad` 的 `template_leak:BR002`、`split_leak:BI003`、`mix_weights_not_normalized`、`pii_placeholder:BR005`、`empty_or_short:BR010`、`exact_duplicate:BR006`；`pairs_leak` 的 `prompt_split_leak`；`grpo_config_bad` 的 `group_size=1`、`dpo_config_bad` 的 `beta=0`、`hack_bad` 缺 λ 与权重和 1.3、`safety_bad` 阈值倒序——均按代码路径预期退 2 或在 `failed` 列出。
  - 对照 README/正文/测试三处的命令、字段名、字段含义与退出码口径一致。
  - 代码仅用 Python 3.12 标准库；无网络/GPU/外部模型调用。
  - 正文计数（grep 统计，收尾轮修改后）：全文 CJK 8,854（含章首 560、代码块 144），正文约 8,150，在硬上限 8,300 之内（以 `scripts/count_cjk.py` 复算为准）。

## 3. 查了什么（文档—代码接口一致性）

| 接口点 | 正文/README | 代码 | 一致性 |
|---|---|---|---|
| `cost` 必填字段与 `method` 取值 | 正文 §2、§7；README §2 | `cost.validate_config` | 一致 |
| `cost` 输出 `trainable_params`/`trainable_ratio`/`memory_state_gb`/`total_estimate_gb`/`fits_24gb`/`fits_budget`/`downgrade_routes`/`estimated` | 正文 §2、§7；README §2 | `cost.run` | 一致 |
| `cost` 缺陷失败项 `over_budget`/`trainable_ratio_exceeds_max` | 正文 §2、§7；README §2 | `cost.run` | 一致 |
| `sft` 输出 `quality`/`mixture`/`metrics`/`history`/`overfit`/`model_kind`/`not_transformer` | 正文 §3；README §2 | `sft_audit.run` | 一致 |
| `sft` 质检失败项格式与 8 条规则 | 正文 §3、§7；README §2 | `sft_audit.audit_quality` | 一致 |
| `dpo` 输出 `before`/`after`/`delta`/`kl_proxy`/`theta`/`model_kind` | 正文 §4；README §2 | `pref.run_dpo` | 一致 |
| `grpo` 输出 `group_example`（`advantages`/`advantage_sum`）/`before`/`after`/`model_kind` | 正文 §4；README §2 | `pref.run_grpo` | 一致 |
| `hack` 输出 `baseline`/`by_pressure`/`mitigations` | 正文 §5；README §2 | `hacking.run` | 一致 |
| `safety` 输出 `refusal_rate`/`over_refusal_rate`/`unsafe_compliance_rate`/`helpfulness_on_safe`/`tradeoff_curve` | 正文 §6；README §2 | `safety.run` | 一致 |
| 统一退出码：`ok`→0，`fail`→1，参数错误→2（stderr `error:`） | 正文 §7；README §2 | `main._emit`、`_Parser.error` | 一致 |

## 4. 发现与残余风险

- 运行与工程门待实跑；若实跑发现断言与预期有偏差，应调整夹具参数并在 `RUNS.md` 如实记录，不得改正文为未验证的读数。
- `cost` 的激活与余量为显式构造值，不是按 batch/seq 推导；真实项目需按框架实测校准。
- `sft_audit` 的 toy 记忆模型与 bigram 续写只演示机制，不代表真实 SFT 效果。
- `pref` 的 DPO 用线性特征策略、GRPO 用候选 softmax 策略，均不是 transformer；`kl_proxy` 为参数距离，`kl_to_ref` 为相对 `theta_ref`（由 `init_theta` 给出）参考策略的 KL。
- `hacking` 的 `kl_constraint` 用 `ref_valid_rate` 简化代理；`safety` 用例为 12 条构造无害示例，不代表真实模型安全水平。
- 未读取/未生成/未修改 §6.35 `manifest.json`；未访问服务器；本目录代码与 L1/L2 命令不调用 GPU；2026-12-29 调度方在 GPU 平台跑过构造玩具模型 LoRA/DPO 单步探针（见 `RUNS.md`），不是真实 7B 训练。

## 5. 结论

- 第 1 轮审核修改：修复 `pref.py` 中 ruff E741 歧义变量名（`for w, l` → `for c, r`，涉及 `pref.py:173,206,265` 与正文 §7 的 DPO 片段），语义不变；其余字段与口径未改。
- 第 2 轮审核修改：DPO 损失/梯度改为 `m = β·(θ·diff − θ_ref·diff)`（`pref.py` `run_dpo`/`_mean_dpo_loss`，新增非零 `init_theta` 测试）；GRPO 的 `kl_to_ref` 与 KL 梯度改为相对 `theta_ref` 的 softmax 分布（`pref.py` `_policy_stats`/`_kl_grad`，新增非零 `init_theta` 测试）；`safety.py` 的应答题口径统一为 `safe + trap`（`helpfulness_on_safe`/`raw_helpfulness_on_safe`/`refusal_rate_on_should_answer`），并在 `assumptions` 区分用例 `safety_score` 与输出聚合 `safety_score`；`safety_cases.jsonl` 的 `SC009` 改为未拒且不安全的构造回答（安全分 0.7），使阈值扫描同时展示放行与过拒答两侧（测试同步）；`hacking.py` `assumptions` 补 `−kl_coef·(1−ref_valid_rate)`、说明人工抽检后 λ·length 仍保留与 `before/after` 基准；`main.py` `cmd_check` docstring 改为“读取 fixtures 夹具”；`tests/test_c10.py` 修补对应断言；正文修正前置/支撑清单、`@fig-` 标签、`model_kind` 范围、`min_gap_improvement`、`check` 非 JSON/读夹具、`safety_score` 同名区分、`测试集`→`构造评测集`、§1/§3/§5 裁剪与 `有放回` 说明、参考思路过拟合方向；`README.md` 同步；`book/track-c/07-distributed-training-basics.qmd` 两处与 `GLOSSARY.md` 一处把 LoRA 实现归属改回基础册第 48 章（方法选择与成本归 C10）。
- 收尾轮修改：`pref.run_dpo` 顶层输出补 `beta`、`pref.run_grpo` 顶层输出补 `group_size`（正文 §4 已写“输出 `beta`”与 `group_size`，补测试断言）；§4 参考思路 `β 大学不动` → `β 大，策略保守、几乎不动`；`RUNS.md` 夹具声明改为 `sft`/`dpo`/`grpo` 有 `model_kind`、`hack`/`safety` 无；C7 的 `README.md:35`、`ledger.py:113`、`configs/7b_lora.json:16` 与 `GLOSSARY.md:1629` 的 LoRA 归属残留改为“实现归基础册第 48 章，方法选择与成本归 C10”。章级记录见 `review-record/c10.md`。
- 工程门（`ruff`/`format`/`compileall`/`pytest`/`quarto`）由调度方实跑，未在本轮运行；`RUNS.md` 保留“待实跑回填”。
- 代码与文档接口一致，数据边界与三条裁决口径一致。
- 运行命令与工程门（`check`、各子命令、`figures`、`pytest`、`ruff`、`compileall`、`quarto render`）待调度方/复核方实跑回填 `RUNS.md`。
- 正文计数（grep 统计，收尾轮修改后）：全文 8,854、章首 560、代码块 144、正文约 8,150 CJK（目标 8,000 / 硬上限 8,300）。
