# C13 蒸馏、小模型与论文复现：toy 蒸馏、toy 剪枝、toy 同源模型合并与复现记录校验

> **数据声明**：测试夹具，不是数据集；不用于业务读数；不进入案例圣经。本目录 `fixtures/` 中的配置与复现记录全部是构造测试夹具（`estimated: true`、`not_real_model: true`），不是真实模型权重、真实论文或真实实验结果；不用于业务读数。`kdistill`/`prune`/`merge`/`repro` 输出都是 toy 分类器/toy 权重上的构造实验或记录校验，不是真实模型效果、真实剪枝/合并结论或真实论文复现；全部只做机制演示。本目录不联网、不调用 GPU、不调用外部模型或教师 API、不需要 API key；不提供真实训练/剪枝/合并脚本；未访问服务器、未改动 GPU 资源表（2026-12-29 调度方在 GPU 平台跑过构造玩具模型探针，见 `RUNS.md`，不是真实模型实验）。

本目录是方向 C 第 13 章（C13）《蒸馏、小模型与论文复现》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c13
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。运行命令（`kdistill`/`prune`/`merge`/`repro`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试、`ruff`、只跑运行命令并标“未运行”。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c13`）执行。**所有参数必须显式传入，没有默认值**：`kdistill` 要 `num_classes`、`num_features`、`n_train`、`n_test`、`seed`、`cluster_spread`、`teacher_hidden`、`student_hidden`、`teacher_steps`、`teacher_lr`、`student_steps`、`student_lr`、`temperature`、`alpha`（可选 `variants`）；`prune` 要 `num_classes`、`num_features`、`hidden_units`、`n_train`、`n_test`、`seed`、`cluster_spread`、`steps`、`finetune_steps`、`lr`、`scheme`、`sparsity`（可选 `variants`）；`merge` 要 `num_classes`、`num_features`、`n_val`、`n_base_train`、`n_train_per_task`、`seed`、`cluster_spread`、`task_shift`、`base_steps`、`finetune_steps`、`lr`、`top_k_pct`、`slerp_t`、`base_id`、`architecture`、`tokenizer`、`candidates`（每个候选要 `candidate_id`、`base_id`、`architecture`、`tokenizer`、`seed`、`task`，其中候选自己的 `seed` 决定任务数据、`task` 映射到偏重类别）；`repro` 要 `record_id`、`reproduction_level`、`checklist`、`seeds`、`protocol`、`claims`、`record_declares_reproduced`、`unverified`。缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py kdistill --config fixtures/kdistill_ok.json
python main.py kdistill --config fixtures/kdistill_bad.json
python main.py prune --config fixtures/prune_ok.json
python main.py prune --config fixtures/prune_bad.json
python main.py merge --config fixtures/merge_ok.json
python main.py merge --config fixtures/merge_bad.json
python main.py repro --config fixtures/repro_ok.json
python main.py repro --config fixtures/repro_statistical.json
python main.py repro --config fixtures/repro_not_reproduced.json
python main.py repro --config fixtures/repro_trend.json
python main.py repro --config fixtures/repro_bad.json
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填具体读数）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `kdistill --config fixtures/kdistill_ok.json` | 4 类 6 维、教师 16/学生 6、T=2、α=0.7 | `ok` | 0 | `teacher_accuracy`、`student_hard_accuracy`、`student_kd_accuracy`、`kd_minus_hard`、`student_kd_loss`、`teacher_soft_entropy`、4 个 `variants` |
| `kdistill --config fixtures/kdistill_bad.json` | T=0、α=1.5、学生容量 20>教师 12 | `fail` | 1 | `failed` 含 `temperature_non_positive`、`alpha_out_of_range`、`student_capacity_gt_teacher:20>12` |
| `prune --config fixtures/prune_ok.json` | 8 隐层 × 6 维、unstructured 0.5、2 个 variants | `ok` | 0 | `pruned_count`、`remaining_params`、`remaining_ratio`、`toy_metric_before/after_prune/after_finetune`、`sparsity_not_equal_speedup: true`、`variants`（结构化 0.5 的 `pruned_count=24`） |
| `prune --config fixtures/prune_bad.json` | 结构化 8×0.3 非整除、变体 sparsity=1.5 | `fail` | 1 | `failed` 含 `structured_rows_not_integral:main`、`sparsity_out_of_range:bad_range` |
| `merge --config fixtures/merge_ok.json` | 3 同源候选（各自 seed/task 有效）、top_k_pct=0.5、slerp_t=0.5 | `ok` | 0 | `lineage_ok`、`methods` 四项的 `accuracy`、`sign_conflict_rate`、`ties_trim_ratio` |
| `merge --config fixtures/merge_bad.json` | 基座/架构/tokenizer 不一致、top_k_pct=1.5 | `fail` | 1 | `failed` 含 `lineage_base_mismatch:MRB01`、`lineage_architecture_mismatch:MRB02`、`lineage_tokenizer_mismatch:MRB02`、`top_k_pct_out_of_range` |
| `repro --config fixtures/repro_ok.json` | bitwise、1 seed、全等 | `ok` | 0 | `reproduction_level=bitwise`、`reproduction_status=reproduced`、`checks`、`claim_comparison` |
| `repro --config fixtures/repro_statistical.json` | statistical、3 seed、均值在容差内 | `ok` | 0 | `reproduction_status=statistical_only`（有效记录，不是缺陷） |
| `repro --config fixtures/repro_not_reproduced.json` | statistical、3 seed、超容差 | `ok` | 0 | `reproduction_status=not_reproduced`、`unverified_claims` 非空（有效记录，不是缺陷） |
| `repro --config fixtures/repro_trend.json` | trend、3 seed、超容差但 `claim.trend=higher` 方向一致 | `ok` | 0 | `reproduction_status=trend_only`、`claim_comparison[0].trend_ok=true` |
| `repro --config fixtures/repro_bad.json` | 缺清单、单 seed 宣称统计、测试集调参、未查污染、超容差宣称已复现、未写未验证 | `fail` | 1 | 六类 `failed` 全部出现 |
| `check` | 内置断言 | — | 0 | `check: ok（4 组断言通过）` |

`out/` 副本规则：要改配置做对照实验（如扫 `T`/`α`、剪枝稀疏度、`top_k_pct`/`slerp_t`）时，先建 `out/` 目录，把 `fixtures/` 里的夹具复制到 `out/` 再改副本运行，**不要改 `fixtures/` 源**（PowerShell：`New-Item -ItemType Directory -Force out`、`Copy-Item fixtures/prune_ok.json out/prune_ok_copy.json`；bash：`mkdir -p out`、`cp fixtures/prune_ok.json out/prune_ok_copy.json`）。

**统一口径**：各数据子命令输出 JSON 到 stdout，均含 `status`（`ok`/`fail`）、`failed`、`warnings`、`estimated: true`、`model_kind`、`not_real_model: true`、`assumptions`、`unverified`、`fixture_note`、`not_real_model_note`。`*_bad.json` 约定：输入结构完整但业务校验不通过 → `status: "fail"`、退出码 1、`failed` 写失败项；缺字段、类型错误、JSON 解析失败、未知子命令 → 退出码 2、stderr 打印 `error:`。`check` 只打印纯文本。退出码：`ok` → 0；`fail` → 1；参数/输入/夹具错误 → 2。

## 3. 各子命令字段

- **`kdistill`**（toy softmax 分类器，`model_kind: "toy_softmax_classifier"`）：`teacher_accuracy`、`student_hard_accuracy`、`student_kd_accuracy`、`kd_minus_hard`、`student_hard_loss`（测试集硬标签交叉熵）、`student_kd_loss`（测试集按定义算的 KD 损失，含 `α·T²` 尺度，与 `student_hard_loss` 目标不同、不可直接比大小）、`temperature`、`alpha`、`teacher_soft_entropy`（T=1 的教师平均熵）、`class_count`、`variants`（`temperature`、`alpha`、`student_kd_accuracy`、`student_kd_loss`、`soft_entropy_at_T`）。判决线：`temperature<=0` → `temperature_non_positive`；`alpha` 不在 [0,1] → `alpha_out_of_range`；`student_hidden > teacher_hidden` → `student_capacity_gt_teacher`；变体非法 → `invalid_variant_temperature`/`invalid_variant_alpha`；判 `fail` 时只返回字段与 `failed`，不返回读数。
- **`prune`**（toy 权重，`model_kind: "toy_weights"`）：`scheme`、`sparsity`、`pruned_count`（只按 `w1` 元素计，结构化整行 6 个权重一起计，`b1`/`w2` 置零不计入）、`remaining_params`、`total_w1_params`、`remaining_ratio`、`toy_metric_before`、`toy_metric_after_prune`、`toy_metric_after_finetune`、`finetune_keeps_pruned_zero`、`sparsity_not_equal_speedup: true`、`variants`。结构化剪枝同时置零该隐层单元的 `b1` 与 `w2` 列并在微调中冻结；`finetune_keeps_pruned_zero` 对结构化检查 `w1` 掩码与 `b1`/`w2` 列均为 0；toy 不减少前向维度、不测速度。判决线：主配置 `scheme` 未知、缺字段或类型错误退 2 并打 `error:`；变体 `scheme` 未知或 `sparsity` 不在 [0,1) → `invalid_variant_scheme`/`invalid_scheme`；结构化 `hidden_units × sparsity` 非整数行 → `structured_rows_not_integral`；剪后微调若把已剪位置改成非 0 → `pruned_weights_not_kept_zero_after_finetune`。
- **`merge`**（toy 线性 softmax，`model_kind: "toy_weight_merge"`）：`base_id`、`architecture`、`tokenizer`、`lineage_ok`、`base_accuracy`、`candidate_accuracies`、`methods`（`soup_uniform`/`soup_greedy`/`slerp`/`ties` 各自 `accuracy` 与元数据）、`sign_conflict_rate`、`ties_trim_ratio`。判决线：候选为空 → `candidates_empty`；`top_k_pct` 不在 (0,1] → `top_k_pct_out_of_range`；`slerp_t` 不在 [0,1] → `slerp_t_out_of_range`；候选 `base_id`/`architecture`/`tokenizer` 与基座不一致 → `lineage_*_mismatch:<id>`；候选少于 2 个 → `at_least_two_candidates_required_for_slerp`。**只做同源合并与同源校验，不做异源对齐。**
- **`repro`**（复现记录校验器，`model_kind: "reproduction_record_checker"`）：`record_id`、`reproduction_level`、`reproduction_status`、`record_declares_reproduced`、`seed_count`、`checks`、`claim_comparison`、`verified_claims`、`unverified_claims`。`reproduction_level` ∈ `bitwise`/`statistical`/`trend`/`paper_only`；`reproduction_status` ∈ `reproduced`/`statistical_only`/`trend_only`/`paper_only_unverified`/`not_reproduced`/`incomplete`。判决线：清单缺字段 → `missing_checklist:<field>`；缺 seed → `missing_seeds`；单 seed 宣称统计复现 → `single_seed_claiming_statistical`；测试集用于调参 → `eval_set_used_for_tuning`；未查污染 → `contamination_not_checked`；未写未验证 → `missing_unverified_note`；`record_declares_reproduced` 为 true 且任一主张超容差（且不是 `paper_only`）→ `declared_reproduced_but_out_of_tolerance`；复现值与 seed 数不一致 → `reproduced_values_seed_count_mismatch:<claim_id>`；负容差 → `negative_tolerance:<claim_id>`；`claim.trend` 不在 `higher`/`lower`/`same` → 退 2 并打 `error:`。`verified_claims` 仅指达容差的主张；趋势复现超容差，只记 `claim_comparison[].trend_ok=true`，不进 `verified_claims`、仍在 `unverified_claims`。趋势等级只按 `claim.trend` 做单值方向检查（`same` 表示在容差内，归 `statistical_only`），不做排序检查，排序另按 C2 口径。有效记录但只达统计复现/未复现时 `status: ok`（不是夹具缺陷）。

## 4. 工程门

在 `c13` 目录执行（`pytest`/`ruff` 首次安装需联网一次；离线环境先跑运行命令并标“工程门待补跑”）：

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`tests/test_c13.py` 是软件测试（验证函数与命令行行为），不是模型评测、不是论文复现结论；`tests/test_practice.py` 仅放练习断言，`practice.py` 未实现时自动 skip（4 个 TODO 非必做，实现后跑 `python -m pytest -q tests/test_practice.py` 断言通过即算完成，不影响必做与工程门）。

## 5. 未验证

- 真实 LLM 蒸馏、真实模型剪枝/合并与真实硬件稀疏加速、真实多卡复现均未验证（只作正文 L3 地图）；
- 异源合并与置换对齐（Git Re-Basin 等）只在正文边界与 L3 地图一句话点到，不在本目录实现；
- macOS/Linux、远端 CI、干净环境重装未验证；
- 未访问服务器、未改动 GPU 资源表；2026-12-29 调度方在 GPU 平台跑过构造玩具模型探针（见 `RUNS.md`），不是真实模型实验；未读取、未生成、未修改任何已登记的继续预训练与对齐实验包清单。
