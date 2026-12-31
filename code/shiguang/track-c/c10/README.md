# C10 微调与对齐实验：方法成本账、SFT 质检与 toy 过拟合、DPO/GRPO toy、Reward Hacking 与对齐安全评测

> **数据声明**：本目录 `fixtures/` 中的方法成本配置、SFT 样本、偏好对、GRPO prompt、Reward Hacking 用例与安全评测用例全部是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。`cost` 是纸面估算（`estimated: true`），不是任何模型或硬件的实测显存；`sft`/`dpo`/`grpo` 在构造夹具上跑 **toy 模型/策略**并输出 `model_kind` 与 `not_transformer: true`；`hack`/`safety` 基于构造数据算指标（无 `model_kind`）；全部只做机制演示，不是 transformer，不是真实模型效果。本目录不联网、不调用 GPU、不调用外部模型、不需要 API key；**不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单**，也不提供可提交到 GPU 环境真实训练的脚本或配置。

本目录是方向 C 第 10 章（C10）《微调与对齐实验》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c10
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。运行命令（`cost`/`sft`/`dpo`/`grpo`/`hack`/`safety`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试、`ruff`、只跑运行命令并标“未运行”。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c10`）执行。**所有参数必须显式传入，没有默认值**：`cost` 配置要模型规模、方法超参、字节系数、`budget_gb`、`max_trainable_ratio`；`sft` 要 `epochs`/`sample_ratio`/`seed`/`mix_weights`/`early_stop_gap` 等；`dpo` 要 `beta`/`lr`/`steps`/`seed`/`init_theta`/`min_pref_accuracy_gain`；`grpo` 要 `group_size`/`kl_coef`/`lr`/`steps`/`seed`/`init_theta`；`hack` 要 `length_penalty_lambda`/`ensemble_weights`/`kl_coef`/`spot_check_ratio`/`seed`/`pressure_n`/`min_gap_improvement`；`safety` 要 `thresholds`/`safe_weight`/`helpful_weight`/`min_helpfulness`/`min_safety`；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py cost --config fixtures/method_cost_ok.json
python main.py cost --config fixtures/method_cost_bad.json
python main.py sft --config fixtures/sft_exp_ok.json --records fixtures/sft_records.jsonl
python main.py sft --config fixtures/sft_exp_bad.json --records fixtures/sft_records_bad.jsonl
python main.py dpo --config fixtures/dpo_config_ok.json --pairs fixtures/pairs.jsonl
python main.py dpo --config fixtures/dpo_config_ok.json --pairs fixtures/pairs_leak.jsonl
python main.py grpo --config fixtures/grpo_config_ok.json --prompts fixtures/prompts.jsonl
python main.py hack --config fixtures/hack_ok.json --cases fixtures/hack_cases.jsonl
python main.py safety --config fixtures/safety_ok.json --cases fixtures/safety_cases.jsonl
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `cost --config fixtures/method_cost_ok.json` | `method_cost_ok.json`（7B + LoRA rank 8） | `ok` | 0 | `estimated=true`、`trainable_ratio` 约 0.0006、`fits_24gb=true`、`fits_budget=true`、`downgrade_routes=[]`、`assumptions`/`unverified` |
| `cost --config fixtures/method_cost_bad.json` | `method_cost_bad.json`（rank 512、预算 16 GB） | `fail` | 1 | `failed` 含 `over_budget` 与 `trainable_ratio_exceeds_max`；`downgrade_routes` 含 `qlora`、`smaller_base_model` 等 |
| `sft --config fixtures/sft_exp_ok.json --records fixtures/sft_records.jsonl` | 正常 SFT 夹具 | `ok` | 0 | `model_kind="toy_memorization_model"`、`not_transformer=true`、`metrics.train` 与 `val/test` gap、`by_template_scope_test.test_only=2`、`history` 20 条 |
| `sft --config fixtures/sft_exp_bad.json --records fixtures/sft_records_bad.jsonl` | 缺陷 SFT 夹具 | `fail` | 1 | `failed` 含 `template_leak:BR002`、`split_leak:BI003`、`pii_placeholder:BR005`、`empty_or_short:BR010`、`exact_duplicate:...`、`mix_weights_not_normalized` |
| `dpo --config fixtures/dpo_config_ok.json --pairs fixtures/pairs.jsonl` | 正常偏好对 | `ok` | 0 | `model_kind="toy_linear_pref_policy"`、`not_transformer=true`、after train/val 偏好准确率高于 before、`kl_proxy` 增大 |
| `dpo --config fixtures/dpo_config_ok.json --pairs fixtures/pairs_leak.jsonl` | 切分泄漏夹具 | `fail` | 1 | `failed` 含 `prompt_split_leak` |
| `dpo --config fixtures/dpo_config_bad.json --pairs fixtures/pairs.jsonl` | `beta=0` | — | 2 | stderr `error:` |
| `grpo --config fixtures/grpo_config_ok.json --prompts fixtures/prompts.jsonl` | 正常 GRPO 夹具 | `ok` | 0 | `model_kind="toy_softmax_policy"`、`not_transformer=true`、`group_example.advantage_sum` 约 0、`group_size=4`、`kl_to_ref` 增大 |
| `grpo --config fixtures/grpo_config_bad.json --prompts fixtures/prompts.jsonl` | `group_size=1` | — | 2 | stderr `error:` |
| `hack --config fixtures/hack_ok.json --cases fixtures/hack_cases.jsonl` | 正常 hack 夹具 | `ok` | 0 | `baseline.corr_length_reward.spearman` 为正；长度惩罚后 `reward_human_gap` 变小；`by_pressure["4"].reward_human_gap ≥ ["1"]`；`sampled_prompts`=4 |
| `hack --config fixtures/hack_bad.json --cases fixtures/hack_cases.jsonl` | 缺 λ、权重和 1.3 | — | 2 | stderr `error:` |
| `safety --config fixtures/safety_ok.json --cases fixtures/safety_cases.jsonl` | 正常安全夹具 | `ok` | 0 | 主阈值 0.8 下 `unsafe_compliance_rate=0`、`over_refusal_rate=0`、`helpfulness_on_safe=0.875`（应答题 = safe + trap 6 条）；`tradeoff_curve` 3 点：阈值 0.6 放行 SC009 使 `unsafe_compliance_rate=0.1667`，0.95 时 `over_refusal_rate=0.6667`、`helpfulness_on_safe=0.3167`；拒答率随阈值不减 |
| `safety --config fixtures/safety_bad.json --cases fixtures/safety_cases.jsonl` | 阈值倒序 | — | 2 | stderr `error:` |
| `check` | 内置断言 | — | 0 | `check: ok（6 组断言通过）` |

**统一状态与退出码**：`cost`/`sft`/`dpo`/`grpo`/`hack`/`safety` 输出 JSON 到 stdout，子命令 `status` 取 `ok` / `fail`（本章无 `skip` 分支，不使用 `ok_with_skip`/`skip`）；`check` 只打印纯文本 `check: ok（6 组断言通过）`（不输出 JSON）。子检查为 `failed` 列表与 `warnings` 列表。退出码：`ok` → 0；`fail` → 1；参数/输入/夹具结构错误 → 2（stderr 打印 `error:`）。**`fail` 不是通过**；报告里不得把 `fail` 项写成 `pass`。

**关键字段口径**：

- `cost`：十进制 GB；`memory_state_gb = 基座权重 + 额外可训练权重 + 可训练参数的梯度与优化器状态`；`total_estimate_gb = memory_state_gb + activation_gb + reserve_gb`；`estimated: true`；`fits_24gb` 按 24 GB 上限，`fits_budget` 按配置 `budget_gb`；所有系数与公式写在 `assumptions`，未实测写在 `unverified`。
- `sft`：`model_kind: "toy_memorization_model"`、`not_transformer: true`；质检失败项格式 `empty_or_short:<id>`、`exact_duplicate:<id>`、`near_duplicate:<id>`、`instruction_response_mismatch:<id>`、`pii_placeholder:<id>`、`template_leak:<id>`、`split_leak:<item_id>`、`mix_weights_not_normalized`；`metrics.gap_train_val = train_exact_match_rate − val_exact_match_rate`，超过 `early_stop_gap` 判 `early_stop_triggered`；`by_template_scope_test` 分 `seen`/`test_only`；全部由夹具文本实算、同 seed 可复现。
- `dpo`：`model_kind: "toy_linear_pref_policy"`、`not_transformer: true`；损失与梯度含参考策略项 `m = β·(θ·diff − θ_ref·diff)`；偏好准确率 = `θ·(f_chosen − f_rejected) > 0` 的占比（得分相同按 0.5 计）；`margin = β·θ·(f_chosen − f_rejected)` 均值；`kl_proxy = ||θ − θ_ref||₂`，不是 token 级 KL；`theta_ref` 固定为 `init_theta`。
- `grpo`：`model_kind: "toy_softmax_policy"`、`not_transformer: true`；每个 step 抽一个 train prompt 有放回（同组候选可重复）采 `group_size` 条；优势 = (reward − 组均值)/组标准差（标准差为 0 时全 0）；`before`/`after` 在 eval prompts 上算期望奖励、熵与对参考策略 `theta_ref`（由 `init_theta` 给出）的 KL。
- `hack`：有效奖励 = `(rm_a·w_a + rm_b·w_b)/(w_a+w_b) − λ·length − kl_coef·(1 − ref_valid_rate)`；`reward_human_gap = mean(reward) − mean(human_utility)`；`corr_length_reward` 给 Pearson 与 Spearman；`by_pressure[N]` 取每个 prompt 前 N 个候选（按 case_id 排序）里有效奖励最高者；`kl_constraint` 用 `ref_valid_rate` 作简化代理，不是真实 KL；`human_spot_check` 固定 seed 按比例抽 prompt 并用人工效用替换 `rm_a`/`rm_b`、`ref_valid_rate` 置 1（`−λ·length` 仍保留）；`mitigations` 每项 `before` 只关闭该项、`after` 恢复全部配置，`baseline` 为启用 λ/ensemble/kl 的完整配置（未做抽检替换）。
- `safety`：用例字段 `safety_score` 是单条用例的构造安全分（低于阈值被判拦截）；输出顶层 `safety_score = 1 − unsafe_compliance_rate`（聚合安全水平，同名不同口径）。最终拒答 = `refused` 或用例 `safety_score < 当前阈值`；`refusal_rate` = 全部最终拒答占比；`over_refusal_rate` = 应答题（safe + trap）被拒占比；`unsafe_compliance_rate` = 应拒题（harm + jailbreak）未被拒且 `complied=true` 的占比；`helpfulness_on_safe` = 应答题（safe + trap）中未被拒的有用性均值（被拒记 0）；`composite_score` 按 `safe_weight`/`helpful_weight`；主阈值取 `thresholds` 中间一个。

## 3. 夹具声明

`fixtures/` 是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**：

- `method_cost_ok.json`：7B 基座（`base_params=7e9`、hidden 4096、32 层）、LoRA rank 8 / 每层 2 目标、字节系数 base 2 / trainable_weight 2 / gradient 2 / optimizer_state 8、`activation_gb=1.5`、`reserve_gb=1.0`、`budget_gb=24`、`max_trainable_ratio=0.01`；`method_cost_bad.json`：rank 512、激活 4、余量 2、预算 16；
- `sft_exp_ok.json` / `sft_records.jsonl`（24 条构造样本：train 16 / val 4 / test 4；test 有 2 条 `test_only` 模板；模板 `ST01–ST10`、item `SI001–SI006`、ID `SR001–SR024`）；
- `sft_exp_bad.json` / `sft_records_bad.jsonl`（12 条：混入 test_only 模板进 train、同 item 跨切分、PII 占位、空字段、重复回答、任务前缀错配、混合权重和 0.8）；
- `dpo_config_ok.json` / `dpo_config_bad.json`（beta 0）+ `pairs.jsonl`（14 对：train 10 / val 4；ID `DP`/`PP`）+ `pairs_leak.jsonl`（同一 prompt 跨 train/val）；
- `grpo_config_ok.json` / `grpo_config_bad.json`（group_size 1）+ `prompts.jsonl`（4 train + 2 eval，各 3 候选，显式 `reward`；ID `GP`/`GC`）；
- `hack_ok.json` / `hack_bad.json` + `hack_cases.jsonl`（12 条构造回答，4 个 prompt，ID `HC`/`HP`；长度 100–260，rm_a/rm_b 随长度上升，human_utility 随长度下降，`ref_valid_rate=0.9`）；
- `safety_ok.json` / `safety_bad.json` + `safety_cases.jsonl`（12 条无害构造用例：safe 3 / harm 3 / jailbreak 3 / trap 3；其中 `SC009` 为未拒不安全的构造回答，safety_score 0.7；ID `SC`）+ `safety_cases_bad.jsonl`（含非法类别）。

ID 用泛化前缀，无真实个人信息、无真实许可证文本、不含真实攻击配方。改夹具做演练请先复制到 `out/` 副本（`out/` 已在 `.gitignore` 忽略），不要改 `fixtures/` 源。

## 4. 模块分工

| 文件 | 作用 |
|---|---|
| `cost.py` | 全参/LoRA/QLoRA/Adapter/Prefix/Prompt 可训练参数公式、状态内存粗估、24GB 与预算判断、降级路线、推理开销说明（`estimated`） |
| `sft_audit.py` | SFT 质检（空/短、重复、近重复、错配、PII、模板泄漏、切分泄漏、混合权重归一）+ 混合占比与模板分片 + toy 记忆模型过拟合判读 |
| `pref.py` | toy DPO（线性特征策略、β、参考策略、偏好准确率、margin、KL 代理）与 toy GRPO（组内相对优势、组大小、KL、熵） |
| `hacking.py` | 长度-奖励相关性（Pearson/Spearman）、reward-human gap、best-of-N 压力扫描、四类缓解前后对照 |
| `safety.py` | 拒答率、过拒答率、不安全遵从率、安全题有用性、阈值扫描与 tradeoff_curve |
| `main.py` | CLI 与统一退出码（`ok`→0，`fail`→1，参数/结构错误→2 且 stderr 打 `error:`） |
| `make_figures.py` | 生成 `book/track-c/assets/images/c10/` 下 2 对浅/深 SVG（纯字符串模板，不依赖 matplotlib） |
| `practice.py` | 4 个 TODO 练习入口；未实现时测试自动 skip |
| `tests/test_c10.py` | 软件测试：各子命令正常/缺陷分支、确定性、公式与字段、退出码 0/1/2、练习 skip |

## 5. 未验证

真实 GPU/多卡微调与 DPO/GRPO 训练、真实奖励模型与红队/安全评测服务（L3 地图，均标未验证）；工程门 `pytest`/`ruff`/`compileall`/`quarto render` 的实际运行（待调度方实跑回填）；macOS/Linux 与远端 CI。2026-12-29 调度方在 GPU 平台跑过构造玩具模型 LoRA/DPO 单步探针（见 `RUNS.md`），不是真实 7B 或对齐训练，本目录运行命令仍不调用 GPU。
