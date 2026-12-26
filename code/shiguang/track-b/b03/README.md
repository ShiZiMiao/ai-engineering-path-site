# B3 推荐系统全链路：合成演示最小链路与模型对照

> **数据声明**：本目录 `data.py` 运行时生成合成演示数据，是**合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 seed，用户/商品各几十到一百、事件千级；ID 用泛化顺序编号（`U001`、`P001`、`E000001`），不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是模型优劣结论，也不作为验收标准答案。本目录不调用真实模型/API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 3 章（B3）的专属代码：四阶段推荐最小链路（多路召回 → 粗排 → 精排 CTR → 重排）、LR 与 FM 的 NumPy 最小实现、ε-greedy 与 Thompson sampling 合成 toy、阶段指标与测试。Python 3.12；CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch。

## 1. 目录

```text
code/shiguang/track-b/b03/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff（版本与 b01/b02 对齐）
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成演示数据（固定 seed=5101；不是数据集）
├── metrics.py           # 阶段专属指标 + 公共评测包只读适配
├── models.py            # LR 与 FM 的 NumPy 最小实现（L2 必做）
├── pipeline.py          # 四阶段链路（多路召回→粗排→精排→重排）与故障注入
├── bandit.py            # ε-greedy 与 Thompson sampling 合成 toy
├── main.py              # CLI：chain / models / bandit / check
├── practice.py          # 5 个 TODO；未实现项 pytest.skip
├── tests/               # pytest：数据、指标、LR/FM、链路口径、bandit、CLI、边界
├── REPORT.md            # 构造示例评估与风险说明（含本机复跑读数回填位）
├── RUNS.md              # 实际跑过的命令与结果
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成演示/测试夹具，不是数据集**；固定内部 `seed=5101`，不落盘 |
| 规模（区间，不作验收线） | 80 用户、60 商品（6 个品类、3 个价格带、10 个冷启动商品）、14 天、每天每用户 3 次曝光；事件由代码生成 |
| 切分 | 时间切分：前 9 天 train、后 5 天 val；所有统计与模型只用 train，val 只算指标；不引入新字段/新数据事实 |
| 排序指标口径 | `ranking.recall_at_k` / `ndcg_at_k` 的分母是该用户在 val 里的全部点击项（未进 final 前 K 条的相关项也计入分母，不会被删）；`ranking.mrr` 只在 final 返回列表里找首个相关位置，未命中（或无 final 行）的用户 MRR 记 0、按全部被评估用户平均；`final_hit_users` 为 final 有命中的用户数，`evaluated_users` 为 val 有点击的用户数 |
| ID 与登记 | 泛化顺序 ID（`U001`/`P001`/`E000001`），不使用已登记教学集的 ID 前缀；不进入 `docs/case-shiguang.md` |
| 与公共模块 | 通用 Recall@K / NDCG@K / MRR / ROC-AUC 只读复用 `code/shiguang/common/evaluation/metrics.py`（按路径别名加载，不复制、不改写）；本目录只补 CTR LogLoss、阶段命中率、候选压缩比、覆盖率、多样性 |
| 模型 | `LogisticRegression`（CTR 基线，回链基础册第 30 章，不重讲训练循环）与 `FM`（二阶隐向量交叉）的 NumPy 最小实现；**Wide & Deep、DeepFM、DCN 只在正文 L1 讲结构与取舍，不在此实现** |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不实现向量召回/ANN、负样本采样、pCTR 校准、eCPM、竞价与 A/B 实验设计；提及时只写“留到后续章” |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b03
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b03
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 4. 命令与预期输出

```powershell
python main.py check
python main.py chain --model lr
python main.py chain --model fm
python main.py chain --model lr --fault popularity_only
python main.py chain --model lr --fault kill_new_items
python main.py models
python main.py bandit
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准）：

- `check`：退出码 0，JSON `status="pass"`，`checks` 含 `reproducible`、`has_events`、`id_prefix_ok`、`splits_present`、`ranking_not_trivial`、`fault_popularity_lowers_stage_hit`、`bandit_ok` 全为 `true`；输出含“不是数据集”声明。
- `chain --model lr`：输出 `stages`（`recall_candidates_total`、`coarse_candidates_total`、`fine_scored_total`、`final_slots_total`、`coarse_compression_ratio`）、`stage_hit_rate`（`recall`、`coarse`、`final`）、`ranking`（`recall_at_k`、`mrr`、`ndcg_at_k`、`evaluated_users`、`final_hit_users`）、`coverage`、`diversity`、`new_item_exposure`、`new_item_share`。候选量在召回→粗排→一屏逐段减少，`fine_scored_total == coarse_candidates_total`（精排不缩量）；Recall@K/NDCG@K 的分母是该用户在 val 里的全部点击项，未进 final 前 K 条的相关项也计入分母，所以整体 Recall@K/NDCG@K 不会因“删分母”恒为 1；`mrr` 是全部被评估用户上的均值（未命中记 0）；读数以本机复跑为准。
- `chain --model lr --fault popularity_only`：`stages.recall_candidates_total`、`stage_hit_rate.recall` 与 `coverage` 明显低于默认链路（只剩热度一路，召回漏）；整体 Recall@K/NDCG@K 仍小于 1，但只反映 final 前 5 条、样本小，**不一定下降，可能小幅反升**；两档故障的 `new_item_share` 都会归零，不能单独当判据。`--fault kill_new_items`：`new_item_exposure=0`、`new_item_share=0.0`，而 `stage_hit_rate.recall` 与 `stages.recall_candidates_total` 基本不变（重排压）。
- `chain --model fm`：与 `chain --model lr` 同一合成数据与阶段，读数以本机复跑为准；不据此写模型优劣结论。
- `models`：写 `out/models.json`，`results` 两行，分别含 `model`（`LogisticRegression` / `FM`）、`n_train`、`n_val`、`auc`、`log_loss`、`train_seconds`、`seed`（`5102` / `5103`）。
- `bandit`：写 `out/bandit.json`，`results` 两行（`eps_greedy`、`thompson`），字段：`rounds`（2000）、`total_reward`、`cumulative_regret`、`explore_ratio`（选择非当前最优臂的轮次占比）、`cold_arm_impressions`、`cold_arm_impression_share`。
- `pytest`：`tests/test_b03.py` 11 条通过；`tests/test_practice.py` 5 条练习 TODO 默认 skipped；合计 11 passed、5 skipped（以实际运行为准）。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 通用指标只读复用 `code/shiguang/common/evaluation/`（`roc_auc_score`、`ranking_metrics`）；b03 不复制、不改写公共包，不重复实现 Recall@K/NDCG@K/MRR/AUC。
- 调度方实跑（2026-12-24，Windows `.venv` Python 3.12，CPU-only，离线；numpy）记录见 `RUNS.md`：`main.py check/chain/models/bandit` 退出码 0，`pytest` 10 passed、5 skipped，`ruff check .` / `ruff format --check .` / `compileall -q .` 通过。该轮发现并修复了 `pipeline.py` 的 `_ranking` 口径问题（漏召回相关项未计入 Recall@K/NDCG@K 分母导致 Recall@5 恒为 1）与 `train_rows` 漏 `clicked` 标签；第 1 轮修改（分母口径、`check` 两项语义检查、测试 11 条）与第 2 轮修改（MRR 未命中记 0、`check` 改为 `fault_popularity_lowers_stage_hit`、故障判据改为阶段命中率/候选总数/覆盖率）后，**代码、测试、字数与 `quarto render` 待调度方再次实跑**（`RUNS.md` 以最新一轮为准）。
- `quarto render book/track-b`（本章加入 `_quarto.yml` 后本地预览）、浏览器深浅图/Mermaid 目检、macOS/Linux、CI 尚未验证。
- 本章 §1 保持通用推荐工作日场景；不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。
