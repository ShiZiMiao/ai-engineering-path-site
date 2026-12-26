# B7 广告算法：合成曝光-点击-转化-竞价日志上的 pCTR/pCVR、概率校准、eCPM/竞价与预算控制对照

> **数据声明**：本目录 `data.py` 运行时生成合成广告竞价与曝光-点击-转化日志夹具，是**合成夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 seed（`GEN_SEED=7101`，竞价请求流 `AUCTION_SEED=7111`），广告主 6 家、广告 12 条、三段曝光日志各千级、竞价请求流数千条为区间；ID 用泛化顺序编号（`ADV…`/`AD…`/`AUID…`/`ARQ…`/`EXP…`），前缀口径是开头连续字母 token，与已登记教学集的字母 token（如 `IM`、`U`、`E`、`EV`、`PR`、`IP`、`SM`、`FAM` 等）不重叠，不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是广告效果结论，也不作为验收标准答案。本目录不调用真实广告平台/竞价服务/外部 API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 7 章（B7）的专属代码：合成广告曝光-点击-转化-竞价日志夹具、最小 pCTR/pCVR 分桶平滑基线、概率校准（Platt scaling 与 Isotonic regression）与业务阈值、eCPM 计算与 GFP/GSP（含保留价）拍卖、预算控制与流量分配对照，以及测试与文档。Python 3.12；纯 Python/NumPy、CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch、广告平台 SDK、DSP/SSP/ADX、消息队列、数据库或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b07/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成广告夹具与竞价请求流（固定 seed；不是数据集）
├── pctr.py              # 最小 pCTR/pCVR 分桶平滑基线（只用曝光前特征）
├── calibrate.py         # 校准分箱读数、Platt scaling、Isotonic regression、业务阈值
├── auction.py           # eCPM 计算、GFP/GSP 与保留价最小拍卖
├── budget.py            # 预算控制与流量分配：greedy/budget_cap/uniform_pacing/freq_cap
├── metrics.py           # 公共评测包只读别名加载 + 本地补充（LogLoss、校准分箱、集中度）
├── main.py              # CLI：pctr / calibrate / auction / budget / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、pCTR、校准、eCPM/竞价、预算、CLI、边界
├── REPORT.md            # 构造示例评估与风险说明
├── RUNS.md              # 实际跑过的命令与结果（未跑标“未验证”）
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成夹具，不是数据集**；固定内部 `seed=7101`（竞价请求流 `7111`），不落盘 |
| 广告主与广告 | 6 家广告主（`ADV001`–`ADV006`，预算 6–22 元教学单位，CPC 或 CPA 计费）、12 条广告（`AD001`–`AD012`，4 个类目，出价与基础 CTR/CVR 为教学假设） |
| 规模（区间，不作验收线） | train/calib/test 三段曝光日志各 1,000–1,500 条；竞价请求流 4,800 条、分 12 个时段；数量以代码为准 |
| 日志字段 | `exposure_id`、`request_id`、`split`、`ad_id`、`adv_id`、`slot`、`segment`、`user_id`、`page_category`、`ad_category`、`clicked`、`converted` |
| 生成口径 | 广告位点击因子 × 类目匹配因子 × 广告基础 CTR 给出真实 pCTR；点击后按基础 CVR × 类目匹配因子转化；日志策略按真实 pCTR 加噪声挑赢家（存在曝光选择偏差） |
| 切分 | train（1,500）/ calib（1,000）/ test（1,000）三段 `exposure_id` 与 `request_id` 不交；train 段流量集中在高点击广告位，calib/test 与竞价流量更均衡 |
| 特征与标签 | `pctr.FEATURE_NAMES = ["ad_id", "match"]`，只用曝光前可得特征；`clicked`/`converted` 不进特征 |
| 竞价请求流 | `AUCTION_SEED=7111`；每个候选带预抽样的 `true_pctr`/`true_pcvr`/`clicked`/`converted` 与 `bid`/`billing`，用于同一请求流上的配对对照 |
| 竞价口径 | eCPM 统一到千次曝光期望收益：CPC `pCTR × bid × 1000`，CPA（按转化出价）`pCTR × pCVR × bid × 1000`；每次曝光期望成本 = eCPM / 1000 |
| 业务阈值代价 | 教学假设：判展示但未点击记 1.0，漏掉会点击记 3.0；不是平台规则 |
| 与公共模块 | 分类指标（`roc_auc_score`、`classification_metrics`）只读复用 `code/shiguang/common/evaluation/metrics.py`（按路径别名 `common_eval_metrics` 加载，不复制、不改写）；公共包未提供可直接复用的校准分箱、LogLoss、曝光集中度等适配，在 `metrics.py` 本地补充并在 README 注明 |
| 校准口径 | 可靠性图与 Brier 定义回链基础册第 29 章 L3；ECE 定义回链 B2《评测体系》“指标落地：阈值、置信区间与成本”一节（基础册第 29 章未讲 ECE）。不重推定义与公式；本地补充只做等宽分箱读数与 ECE/Brier 计算 |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不实现生产级广告服务器/竞价引擎/DSP/SSP；不调用真实服务/API/GPU/联网；不写版本号、价格、榜单、产品结论；VCG 只作文字直觉与选做小算例 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b07
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b07
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

只读阅读路径可不装依赖；L1 验收需按 README 跑通并装 NumPy（pytest/ruff 为开发依赖，首次安装联网，之后运行离线）。规模按 CPU 秒级到几十秒设计。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b07
python main.py check
python main.py pctr
python main.py calibrate
python main.py auction
python main.py budget
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；正文不预填读数，见 `RUNS.md`）：

- 所有子命令都会把 JSON 打印到终端；`pctr`/`calibrate`/`auction`/`budget` 默认同时写入 `out/<子命令>.json`（`--out` 可改路径），`check` 默认只打印、`--out` 才写文件。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`has_ads_and_logs`、`id_prefix_ok`、`splits_disjoint`、`pctr_in_range`、`features_no_labels`、`auction_stream_ok`、`ecpm_formula`、`gsp_payment_not_above_bid` 全为 `true`；输出含“不是数据集”声明。
- `pctr`：写 `out/pctr.json`；含 `features`、`n_train`/`n_calib`/`n_test`、`pctr.{train,calib,test}`（`n`、`positives`、`mean_pred`、`actual_rate`、`log_loss`、`roc_auc`）、`pcvr_clicked_only.{train,calib,test}`。合成夹具预期：`calib` 上 `mean_pred > actual_rate`（训练段流量集中在高点击广告位，原始分系统性偏高）；pCVR 只在点击样本上评估，转化极稀疏时 `roc_auc` 可能为 `null` 并给出原因。基线只用 `ad_id` 与类目匹配两个特征且训练段广告位分布与近期段不同，所以 `calib`/`test` 的 `roc_auc` 接近 0.5 属于预期现象，不代表跑错。
- `calibrate`：写 `out/calibrate.json`；含 `platt_params`、`isotonic_blocks`、`summary.{raw,platt,isotonic}.{calib,test}`（`n`、`ece`、`brier`、`log_loss`、`roc_auc`、`mean_pred`、`actual_rate`）、`business_threshold`（`cost_assumptions`、`selected_on_calib`、`applied_on_test_platt`、`raw_selected_on_calib`、`raw_applied_on_test`）、`test_bins`。Isotonic 先把同分样本聚合成 (标签和, 样本数) 再做 PAVA，重复分数不会错取第一块。校验收敛后预期 Platt/Isotonic 的 `test.ece` 低于 `raw`（以本机复跑为准）；Platt（`a>0`）严格单调，`roc_auc` 与原始分一致；Isotonic 会把不同原始分合并成同值（出现并列），`roc_auc` 可能变化，不与原始分相等。原始分集中在低概率区间，等宽 10 箱会有大量空箱（`empty_bins` 记录下标），Platt 后样本会挤在更少的箱里，这是预期现象。业务阈值：代价 1:3 的盈亏平衡概率是 0.25，本夹具点击率只有个位数百分比、概率远低于 0.25，所以 `selected_on_calib` 会落在 `threshold=1.0`、`selected=0`（全不展示），这是代价与正例率决定的数学结果，不是 bug。
- `auction`：写 `out/auction.json`；含 `ecpm_formula`、`revenue_note`、`sample_request`（首个请求的候选与 eCPM）、`sample_auction.{gsp,gfp}`、`sample_rounds`（首个请求的原始分与 Platt 校准后两组候选级 eCPM、赢家与扣费）、`batch.{raw,platt}.{gfp,gsp}`（`requests`、`served`、`total_revenue`、`avg_ecpm`、`spend_by_advertiser`、`winner_counts`）、`rounds_out`、`vcg_note`。`--reserve` 可设保留价 eCPM；`--rounds-out <路径>` 把逐轮（每条请求的）赢家、扣费与 eCPM 写成 JSON，默认不写。`total_revenue`、`spend_by_advertiser` 与每次 `payment_per_exposure` 都是按预测 `pctr`/`pcvr` 折算的期望值，不是用 `clicked`/`converted` 结算的真实收入。
- `budget`：写 `out/budget.json`；`results` 四个键 `greedy`/`budget_cap`/`uniform_pacing`/`freq_cap`，各含 `served`、`total_budget`、`total_spend`、`budget_completion`、`min_advertiser_completion`、`segment_spend`、`segment_spend_cv`、`nonzero_segments`、`hhi`、`top1_share`、`top3_share`、`active_ads`、`by_advertiser`、`skipped_*`、`revenue`。`total_spend <= total_budget` 是硬约束。`hhi` 是各广告曝光份额平方和（越接近 1 越集中），`top1_share`/`top3_share` 是曝光最多的 1 个 / 3 个广告合计占比；进度按“已过请求数/总请求数”计，与时段进度不完全同步。本夹具读数不保证复现“无 pacing 早耗尽、曝光更集中”，请以实际输出为准，不要拿结构示意当读数。
- `pytest`：`tests/test_b07.py` 主测试通过（含 Isotonic 重复分数单测与夹具端到端测试）；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。5 个 TODO（函数名 → 测试）：`ecpm_cpc` → `test_ecpm_cpc`、`platt_transform` → `test_platt_transform`、`gsp_click_payment` → `test_gsp_click_payment`、`pacing_multiplier` → `test_pacing_multiplier`、`calibration_bin` → `test_calibration_bin`；填写 `practice.py` 对应函数后逐个删掉 `tests/test_practice.py` 的 `pytest.skip`。具体条数以本机复跑为准。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒到十几秒量级；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共评测指标只读复用 `code/shiguang/common/evaluation/metrics.py`：按文件路径以别名 `common_eval_metrics` 加载 `roc_auc_score` 与 `classification_metrics`；本目录 `metrics.py` 的 `classification_summary` 只做“行格式 + 契约角色映射”的薄封装并调用公共包；校准分箱读数、LogLoss、曝光集中度在本地补充（公共包未提供可直接复用的适配，本目录本地补充），不复制、不改写公共包，也不往公共包新增代码。
- 特征与标签边界：`pctr.FEATURE_NAMES = ["ad_id", "match"]` 只用广告 ID 与类目是否匹配；点击/转化标签、`exposure_id`、任何后验字段不进特征；`calibrate` 的校准器只在 calib 段拟合，test 段只评估一次，阈值只在 calib 段选。
- 运行状态：本机尚未复跑（当前环境未执行 `python`/`pytest`/`ruff`/`quarto render`），读数以实际运行为准；`RUNS.md` 列出待复跑命令。
- 本章 §1 保持通用广告算法工作日场景（沿用拾光集市既有设定），不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成曝光-点击-转化-竞价日志不是数据集，不用于推断线上效果、延迟、成本或选型结论；所有读数只反映本套合成夹具与固定超参。
- pCTR/pCVR 为分桶平滑教学最小实现，不是生产广告预估模型；不重推逻辑回归/FM、特征交叉或多任务结构（基础册第 30 章、B3、B5 已讲）。
- 校准为最小 Platt/Isotonic 实现（Newton 迭代 + PAVA），不替代成熟校准库，不做多分类、多目标或联合校准。
- 竞价只做 GFP/GSP 与保留价的最小实现，VCG 只作机制直觉与选做小算例；不是广告服务器，不实现多槽位、质量度、预算约束下的最优机制或策略性出价均衡。
- 预算控制为单请求逐条模拟，不实现实时出价服务、分布式预算一致性与延迟转化归因。
- 不调用真实广告平台/竞价服务/外部服务/GPU；不把 `out/` 当数据集发布；不写版本号、价格、榜单或产品结论。
