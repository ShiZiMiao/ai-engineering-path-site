# B5 推荐模型进阶：合成曝光日志上的序列、双塔召回与多目标排序对照

> **数据声明**：本目录 `data.py` 运行时生成合成曝光日志、行为序列与多标签，是**合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 seed（`GEN_SEED=5301`），用户/商品各几十、曝光事件千级为区间；ID 用泛化顺序编号（`U001`、`P001`、`X000001`、`H000001`），不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是模型结论，也不作为验收标准答案。本目录不调用真实服务/API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 5 章（B5）的专属代码：合成曝光日志与行为序列、四类负样本来源（随机、曝光未点击、Batch 内、热门打压）与假负例清洗（对前三类过滤后合并为 `cleaned`）、时间窗一致性检查、PyTorch CPU 最小双塔召回（精确 top-K，不建 ANN 索引）、DIN 与两个基线（无序列、平均池化）、共享底层三目标多任务模型（点击/转化/停留时长）与单目标 CTR 基线、测试与文档。Python 3.12；CPU-only；依赖 NumPy 与 PyTorch CPU（`torch==2.15.0+cpu`，版本与基础册第 38 章对齐）；无 GPU、无 API key、无 Docker；不引入 ANN 引擎/向量库、推荐训练框架或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b05/
├── README.md            # 本文件
├── requirements.txt     # numpy、torch CPU、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成曝光日志、行为序列与多标签（固定 seed=5301；不是数据集）
├── negatives.py         # 四类负样本来源与假负例清洗（过滤后合并成 cleaned）、采样偏差与时间窗检查
├── two_tower.py         # 双塔召回（用户塔/物品塔、精确 top-K）与负样本策略对照
├── sequence_model.py    # DIN 与两个基线（无序列、平均池化）
├── multitask.py         # 共享底层三目标（点击/转化/停留时长）与单目标 CTR
├── metrics.py           # 公共评测包只读别名加载 + 本地 LogLoss/Recall@K/秩相关等补充
├── main.py              # CLI：seq / neg / tower / multitask / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、负样本、时间窗、双塔、DIN、多目标、指标、CLI
├── REPORT.md            # 构造示例评估与风险说明（含本机复跑读数）
├── RUNS.md              # 实际跑过的命令与结果
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成演示/测试夹具，不是数据集**；固定内部 `seed=5301`，不落盘 |
| 规模（区间，不作验收线） | 60 用户、40 商品、5 个品类、7 天；每用户每天 4 条曝光（约千级曝光）；每次点击生成一条行为记录（点击行为约数百条）；数量以代码为准 |
| 时间切分 | 前 5 天为 `train`、后 2 天为 `val`；`exposure_time < TRAIN_CUTOFF` 记 `train`，否则 `val`；切分由时间决定，不随机 |
| 曝光字段 | `exposure_id`、`user_id`、`item_id`、`exposure_time`、`position`、`clicked`、`converted`（`None` 表示缺失/未回填）、`convert_known`、`convert_delay_seconds`、`convert_time`、`dwell_seconds`、`split` |
| 多标签语义 | 点击 0/1；转化只在点击后可能为正，`convert_known=0` 时 `converted=None`（train 样本只认时间切点前已到达的标签，val 以观测终点为界，另加约 10% 模拟缺失）；停留时长为连续秒（未点击为 0，是有效观测，点击与时长头用全样本） |
| 行为序列 | 由点击记录生成（`event_time` 略晚于曝光）；序列只取严格早于样本曝光时点的记录，最多 8 条，时间间隔分 4 桶 |
| ID 与登记 | 泛化顺序 ID（`U001`/`P001`/`X000001`/`H000001`），不使用已登记教学集的 ID 前缀；不进入 `docs/case-shiguang.md` |
| 时间窗一致 | `neg` 输出 `time_window`：`train_before_val=true`、`future_leak_count=0`、`train_label_future_count=0`、`time_window_aligned=true`；`tests/test_b05.py` 验证人为塞入 val 记录能被抓出、train 已知转化标签不晚于切点 |
| 与公共模块 | `roc_auc_score`、`ranking_metrics`、`classification_metrics`、`regression_metrics` 只读复用 `code/shiguang/common/evaluation/metrics.py`（沿用 b03/b04 的按路径别名加载 `common_eval_metrics` 做法，不复制、不改写）；**公共包未提供 LogLoss、Recall@K、热门占比、秩相关、top-K 重合**，在 `metrics.py` 本地补充并在文件头与本节注明“公共包未提供，本目录补充” |
| 模型范围 | 双塔只做精确 top-K 全量点积（40 件规模）；不实现 HNSW/IVF，不引入 ANN 库；ANN 索引与重合率回链基础册第 54 章，近似 vs 精确对照只在挑战/选做点名 |
| 多目标口径 | 三目标：点击、转化、停留时长（`log1p` 归一后回归）；点击与停留时长用全部样本（未点击记 0 秒），转化损失只对“点击且标签已到达”的样本按掩码计；融合分固定权重 `1.0×p_click + 2.0×p_click×p_convert + 0.5×dwell_norm` 为**教学演示，非业务权重**；不展开概率校准与竞价 |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不实现真实 ANN 引擎/向量库、深度推荐训练平台、多任务训练平台；不调用真实服务/API/GPU/联网；不写模型名/版本/榜单/公司名单；L3 仅正文地图 |

## 3. 安装（Windows PowerShell 与 bash）

`requirements.txt` 带 `--extra-index-url https://download.pytorch.org/whl/cpu` 与 `torch==2.15.0+cpu`；仅本目录需要安装 PyTorch CPU，不改 b01–b04 的依赖。

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b05
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b05
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

也可以通过命令行显式指定 CPU 索引安装 PyTorch：

```powershell
python -m pip install torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
```

只读 L1 不需要安装依赖；跑代码需要 NumPy 与 PyTorch CPU（首次安装联网，之后运行离线）。模型与数据规模按 CPU 秒级到分钟内设计（默认 `dim=12`、`epochs=40/60`，曝光千级）。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b05
python main.py check
python main.py seq
python main.py neg
python main.py tower
python main.py multitask
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；初稿已由调度方实跑、第 1–2 轮修改后待复跑，见 `RUNS.md`；正文不预填读数）：

- 所有子命令都会把 JSON 打印到终端；`seq`/`neg`/`tower`/`multitask` 默认同时写入 `out/<子命令>.json`（`--out` 可改路径），`check` 默认只打印、`--out` 才写文件。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`has_exposures_behaviors`、`id_prefix_ok`、`split_time_order`、`all_strategies_present`、`time_window_aligned`、`has_delayed_or_missing_convert`、`hot_share_higher_for_random_than_downsample`、`seq_models_run`、`tower_runs`、`multitask_runs`、`negatives_cleaned_smaller`、`index_complete` 全为 `true`；输出含“不是数据集”声明。
- `seq`：写 `out/seq.json`；`results` 三行：`no_sequence`、`mean_pool`、`din`，各含 `n_train`、`n_val`、`n_val_with_history`、`auc`、`log_loss`、`train_seconds`；读数只作本机复跑演示，不报模型优劣。
- `neg`：写 `out/neg.json`；含 `n_positives`、`false_negatives_removed`（random/exposure_unclicked/in_batch 三键清洗计数）、`sampling_bias`（四类来源与 `cleaned` 的 `n_negatives`、`distinct_items`、`hot_item_share`、`users_with_negatives`，热门定义为热度前 20% 商品；`hot_item_share` 是**负样本集合**里热门占比）、`time_window`（`split`、`window_start`/`window_end`、`train_before_val=true`、`future_leak_count=0`、`train_label_future_count=0`、`time_window_aligned=true`）。`random` 与 `popularity_downsample` 每个正样本抽满 2 条（抽到正商品重抽），因此 `random.n_negatives` 恰好等于 `n_positives × 2`。
- `tower`：写 `out/tower.json`；`results` 五行（random、exposure_unclicked、in_batch、popularity_downsample、cleaned），各含 `n_positives`、`n_negatives`、`n_val_users`、`recall_at_k`、`hot_share`、`train_seconds`；这里的 `hot_share` 是**推荐 top-K 列表**里热门商品占比，与 `neg` 的负样本集合口径不同，两个数不要混用；`popularity_downsample` 只降负样本热门占比、未做 logQ 校正，其 top-K `hot_share` 可能最高；`time_window_leak_demo` 给 `leaked_val_positives`、`clean` 与 `future_leak` 的 `recall_at_k`/`hot_share` 及 `delta_recall`（构造演示：混入未来窗口正样本后 val Recall@K 被抬高，只说明时间窗一致的必要性）。
- `multitask`：写 `out/multitask.json`；`results` 两行：`single_task_ctr`（`convert_auc`/`dwell_mae` 等为 `null`）与 `multitask`（含 `click_auc`、`click_log_loss`、`convert_auc`、`convert_log_loss`、`dwell_mae`、`dwell_rmse`、`click_convert_rank_corr`、`top20_overlap_click_vs_fusion`、`n_val_convert_known`、`fusion_weights`）；转化损失只对“点击且标签已到达”的样本按掩码计，点击与停留时长用全部样本；`fusion_weights` 为固定权重教学演示。
- `pytest`：`tests/test_b05.py` 主测试通过；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。具体条数以本机复跑为准。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒到几十秒量级（`dim=12`、`epochs=40/60`、单线程 `torch.set_num_threads(1)`）；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共评测指标只读复用 `code/shiguang/common/evaluation/metrics.py`：按文件路径以别名 `common_eval_metrics` 加载 `roc_auc_score`、`ranking_metrics`、`classification_metrics`、`regression_metrics`；本目录不复制、不改写公共包，也不往公共包新增代码。公共包未提供 LogLoss、Recall@K、热门占比、秩相关、top-K 重合与停留时长直接回归入口，`metrics.py` 按本目录口径补充（LogLoss 概率先裁到 `[1e-12, 1-1e-12]`；停留时长回归通过公共包 `regression_metrics` 包装只读调用）。
- 模型与依赖：`two_tower.py`、`sequence_model.py`、`multitask.py` 用 PyTorch CPU 教学最小实现；`torch.set_num_threads(1)` 与固定 seed 保证可复现；`data.py` 合成数据在 CPU 上生成。
- 运行状态：初稿 **2026-12-24 已由调度方本机实跑**（`pytest` 13 passed、5 skipped；`ruff check .`、`ruff format --check .`、`compileall -q .` 通过；见 `RUNS.md`）。第 1–2 轮修改（`data.py`、`negatives.py`、`sequence_model.py`、`tests/test_b05.py`、正文与文档）后的 `main.py` 子命令、`pytest`、`ruff`/`format`/`compileall`、`quarto render` **待调度方复跑**，复跑后回填 `RUNS.md` 与 `REPORT.md` 读数；未跑项一律标“未验证”。CI（`.github/workflows/track-b.yml` 的 b05 安装与测试步骤）留到上线/起草阶段按本 README 补，未接线前标“未验证”。
- 本章 §1 保持通用推荐工作日场景；不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成曝光与行为数据不是数据集，不用于推断线上效果、延迟、成本或选型结论；所有模型读数只反映本套合成夹具与这两个超参。
- 双塔只做精确 top-K；ANN 指标不在本章 L2 验收范围。
- 多目标指标不含概率校准曲线，不代表校准后的 pCTR/pCVR；融合权重为教学演示。
- 不调用真实服务/API/GPU、不引入 ANN 引擎或向量库、不把 `out/` 当数据集发布。
