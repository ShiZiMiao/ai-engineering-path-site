# C13 AI 生成代码审查记录（review-record）

> **数据声明**：测试夹具，不是数据集；不用于业务读数；不进入案例圣经。`kdistill`/`prune`/`merge`/`repro` 是 toy 分类器/toy 权重上的构造实验或复现记录校验器（`estimated: true`、`not_real_model: true`）；全部不是真实模型、真实论文复现或真机实验。**未访问服务器、未改动 GPU 资源表；2026-12-29 调度方在 GPU 平台跑过构造玩具模型探针（见 `RUNS.md`），不是真实模型实验；未读取、未生成、未修改 §6.35 `manifest.json`。**

- 日期：2026-12-28
- 范围：方向 C 第 13 章 C13《蒸馏、小模型与论文复现》参考实现 `code/shiguang/track-c/c13/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示 toy softmax 分类器蒸馏（硬标签 vs KD）、toy 权重剪枝（非结构化/结构化与剪后微调）、toy 同源模型合并（均匀 soup/贪心 soup/SLERP/TIES）、复现记录校验（清单、等级、证据、泄漏）与内置断言；所有数字来自显式配置与 toy 模型/构造记录。
- 产出：`stats_util.py`、`kd_toy.py`、`prune_toy.py`、`merge_toy.py`、`repro_check.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（11 个夹具文件）、`tests/test_c13.py`、`tests/test_practice.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore。

## 我查了什么

- 正确性：`kd_toy` 的 softmax 温度缩放 `softmax(z/T)`、KD 梯度 `(1−α)·(p_s − y) + α·(T·softmax(z_s/T)[c] − T·softmax(z_t/T)[c])`（等价于 `α·T²·CE(教师软分布, 学生软分布)` 对 logits 求导，论文公式 1 的 `T²` 与梯度里的 `T` 两者一致）、`student_kd_loss` 按定义 `α·T²·CE(教师软分布, 学生软分布) + (1−α)·CE(硬标签, 学生硬分布)` 实算（测试集）、`teacher_soft_entropy` 为 T=1 平均熵、`variants` 的 `soft_entropy_at_T` 按变体 T 缩放、同 seed 确定性、`student_capacity_gt_teacher`；`prune_toy` 的绝对幅度排序（并列按行列索引稳定排序）、非结构化 `round(total×sparsity)`、结构化按行 L2 范数升序（整行置零并同时置零 b1/w2 列、微调时冻结）、mask 在微调中固定为 0、`pruned_count` 按元素计（结构化=rows×features）、`remaining_ratio`、toy 不减少前向维度；`merge_toy` 的任务向量、候选自己的 `seed` 生成任务数据、`task` 字符串映射到偏重类别、均匀平均、贪心 soup 从基座开始、整向量球面 SLERP（同向退化线性）、TIES 的全局 top-k trim + 求和 elect sign + 只合同号后平均加回基座、符号冲突率定义；`repro_check` 的清单字段（对齐 C2 七项口径，代码拆 `hyperparams`/`seed` 为 8 字段）、等级与状态判定、单 seed 宣称统计复现、测试集调参、污染未查、超容差宣称已复现、未写未验证。
- 边界：缺参/类型错误/非法枚举走 `ValueError` → CLI 退 2 并打 `error:`；配置缺陷（T≤0、α 越界、学生容量大于教师、sparsity 越界、结构化非整除、候选为空、top_k_pct 越界、基座/架构/tokenizer 不一致、复现记录留缺口）判 `fail`（退 1）并写 `failed`。
- 安全与数据：无网络、无真实模型/论文数据，无密钥；夹具全部构造、ID 泛化（`KD`/`PR`/`MR`/`RP`/`CL`），无真实主机名/账号/模型名/价格；未访问服务器、未改动 GPU 资源表；2026-12-29 调度方在 GPU 平台跑过构造玩具模型探针（见 `RUNS.md`），不是真实模型实验；未读取、未生成、未修改 `§6.35` `manifest.json`。
- 已知实现简化：`kd_toy` 是两层 toy MLP 在全批量梯度下降上的构造实验，未做早停/正则/学习率调度；KD 软目标项梯度只按上式实现、未做额外缩放或分布校正，只用于机制演示；`prune_toy` 只用幅度评分、结构化按行 L2 整行剪（非按头/通道分组），不建模稀疏推理加速；`merge_toy` 是线性 softmax 分类器且只在共享合成簇验证集上评估，贪心 soup 按验证集逐个纳入，SLERP 只作用于前两个候选，TIES 只用全局 top-k、未建模模块级冲突；`repro_check` 只校验记录结构与逻辑一致，不读取论文原文、不验证声明真假。

## 我跑了什么

本机无执行环境：**待调度方实跑** `python main.py ...`（`kdistill`/`prune`/`merge`/`repro`/`check`/`figures`）、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`quarto render`，详见 `RUNS.md`；这些项目不写成“已通过”。代码经人工逐行静态审查（对照任务书 §6.1 CLI 与输出契约、夹具字段与断言逻辑），实际运行结果待调度方补跑后回填。

## 发现与残余风险

- 待实跑确认：`main.py check` 的四组断言与夹具的预期状态尚未经实跑确认；`kd_toy` 的 `student_kd_accuracy` 与 `student_hard_accuracy` 的相对关系依赖构造数据与 seed，正文不写具体读数、不硬断言 KD 必胜；`prune_ok` 的结构化 0.5 与 8 隐层整除成立；`merge_ok` 的贪心 soup 纳入候选数依赖验证集结果，测试只断言集合与取值范围、不断言具体选择；`repro_ok` 的逐位记录与容差 0 需实跑确认相等。
- 4 个 SVG 按 `make_figures.py` 同模板直接落盘，`figures` 重生成待调度方实跑；双主题目检未做；第 1 轮补入第 2 对 SVG 的正文块与 `fig-c13-2-merge-repro` 交叉引用。
- 真实蒸馏训练、剪枝/合并工具与复现平台均未验证（L3 地图）；异源合并与置换对齐不做演示。

## 第 1 轮修订（2026-12-28）

- 正文 §4：补 `::: {#fig-c13-2-merge-repro ...}` 图块与浅/深 2 个 SVG 引用（消除 "图 2 悬空引用"），`CHECKLIST.md` 图表项现与事实一致。
- 正文 §5：复现清单改按 C2 七项口径列（代码 commit、数据版本与数据卡、模型卡、关键超参与 seed、运行环境、复跑命令、结果记录位置），并注明代码拆 `hyperparams`/`seed`；`make_figures.py` 与 2 个 SVG 同步。
- 正文 §2/§3/§4：`top_k_pct` 改为“比例元素”、KD 损失注明 `CE(教师软, 学生软)` 与 `T` 的来源、剪枝说明结构化同时置零 b1/w2 列、toy 不减少维度；§4 同源前提回链改为基础册第 45 章（tokenizer）与 C10（基座，不再错指 C8）；§5 复现等级表统计复现行改为“均值在容差内（校验器不算区间）”；§6 结论措辞说明 `declared_reproduced_but_out_of_tolerance`；§7 `softmax` 片段头改 `stats_util.py` 并保留温度校验、`practice.py` 4 个 TODO 列出函数名；§2 字段表补 `teacher_soft_entropy`（T=1）与 `student_kd_loss`（按定义算）。
- 代码：`kd_toy.eval_kd_loss` 按定义实算 `student_kd_loss`；`prune_toy` 结构化剪枝同时置零 `b1`/`w2` 列并冻结、`pruned_count` 按元素计；`merge_toy` 候选改用自身 `seed`/`task`；`practice.claim_status` 增加可选 `trend` 参数；`tests/test_practice.py` 修正 `test_practice_kd_loss_value`（原断言 0 错误）；`tests/test_c13.py` 补 `student_kd_loss`、结构化 `pruned_count=24`、候选 seed/task 生效断言。
- README 参数清单补 `cluster_spread` 必填、候选 `seed`/`task` 语义、`pruned_count` 按元素计、`student_kd_loss` 口径。
- 以上两项代码改动（KD 损失定义、结构化冻结 b1/w2、候选 seed/task）本机静态审查；`python main.py`/`pytest`/`ruff`/`compileall`/`quarto render` 仍待调度方实跑。

## 第 2 轮修订（2026-12-28，字数压缩）

- 前检：正文 8,378 字超 8,300 上限，按主编意见先删减再送审；同轮所有裁决口径与代码逻辑不动。
- 删减范围（只压铺陈、不压必做与验收）：§2 第 60 行压 2 句、第 70 行长句压短并把 `teacher_soft_entropy` 细节留在表 1；§3 第 108 行删重复尾句、第 116 行删“结构化按行 L2 范数整行置零”重复、第 118 行删重复尾句；§4 第 124 行括号精简；§8 第 296/309 行与 L3 收束句各压 1–2 字。
- 压后计数：总量 ~8,984 CJK，去代码块 171、去章首 555，正文 ~8,258 字（待调度方按 `scripts/count_cjk.py` / `preflight` 复核）。

## 第 3 轮修订（2026-12-28）

- P0 趋势口径：正文 §5 第 173/191/201 行改为“校验器按 `claim.trend` 做单值方向 `higher`/`lower`/`same`，排序另按 C2 口径，不在校验器演示范围”；新增 `fixtures/repro_trend.json`（trend、超容差、`trend="higher"` → `trend_only`），§5 命令、`repro_statistical`/`repro_not_reproduced`/`repro_trend` 说明与 §7 预期补充；`repro_check._validate_structure` 校验 `claim.trend` 取值；trend 等级在容差内优先归 `statistical_only`；`main.py check` 与 `tests/test_c13.py` 补 trend 断言（含去 `trend` 字段 → `not_reproduced`、`trend="up"` → 退 2）；README 补 `repro_trend` 行、`paper_only` 例外与 trend 口径。
- P1 剪枝掉点：正文 §3 第 108 行改“剪完指标可能掉、不保证……本夹具 `prune_ok.json` 主配置在该 seed 下未掉点，`structured_50` variant 才会掉”；`prune_toy.finetune_keeps_pruned_zero` 同时检查结构化被剪单元的 `b1[j]` 与 `w2[*][j]` 为 0。
- P1 `kd_toy.ASSUMPTIONS` 改为 `CE(教师软分布, 学生软分布) + CE(硬标签, 学生硬分布)`（与正文、`eval_kd_loss` 一致）。
- P1 `repro_check.ASSUMPTIONS` 改为七项口径 + 明确列出 8 个顶层字段；补“趋势看单值方向、不做排序检查”。
- P1 `practice.py` TODO 文档：`trend="same"` 归 `statistical_only`（不产生 `trend_only`）；正文 §7/§练习开头写明 4 个 TODO 非必做、实现后跑 `python -m pytest -q tests/test_practice.py` 断言通过即算完成、未实现自动 skip，不影响必做与工程门；README 第 4 节同步。
- 以上均本机静态审查；`python main.py`/`pytest`/`ruff`/`format`/`compileall`/`quarto render` 仍待调度方实跑。
- 同轮为保字数（≤8300）再压正文铺陈：§1 导读/两段流程/收句、§2 四类蒸馏句、§4 同源前提与 merge 段、§5 复现等级/复现段/字段表、§6 实验段、§7 统一口径、自检参考思路；压后总量 ~8,934 CJK，去代码块 171、去章首 555，正文约 8,208 字（待调度方按 `scripts/count_cjk.py` / `preflight` 复核）。

## 评审后小修（2026-12-28）

- `practice.claim_status` docstring 的 `statistical_only` 补入 `level="trend"` 且均值在容差内（与 `repro_check.py:220-222` 一致）；`trend="same"` 明确走 `statistical_only`。
- 正文 §2 字段表与正文句补“`student_kd_loss` 与 `student_hard_loss` 目标不同（含 `α·T²` 尺度）、不可直接比大小，`T` 越大差距越明显”；README `kdistill` 字段说明同步。
- 正文 §5 字段表与 `repro_trend` 说明明确 `verified_claims`/`unverified_claims` 只按是否达容差划分：趋势复现超容差、只记 `claim_comparison[].trend_ok=true`，不进 `verified_claims`、仍在 `unverified_claims`；README `repro` 段与 `tests/test_c13.py` 补 `trend["verified_claims"]==[]`、`trend["unverified_claims"]==["CL01"]` 断言。
- 本机静态审查；工程门仍待调度方实跑。
