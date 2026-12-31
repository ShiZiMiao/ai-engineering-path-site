# B4 特征平台与实时特征：合成演示最小特征平台与在线学习对照

> **数据声明**：本目录 `data.py` 运行时生成合成事件与延迟标签，是**合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 seed，用户/商品各几十、事件千级；ID 用泛化顺序编号（`U001`、`P001`、`E000001`、`S000001`），不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是平台结论，也不作为验收标准答案。本目录不调用真实模型/API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 4 章（B4）的专属代码：特征注册表与声明式定义、离线批量与在线增量两条特征计算路径、内存在线存储（TTL/缺失回退/预测时快照日志）、离线 vs 在线一致性检查与偏差注入、as-of 样本构造与样本时间旅行检查、NumPy 最小逻辑回归的在线 SGD 与周期批量重训对照、测试与文档。Python 3.12；CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch，不引入流处理引擎、特征平台、在线 KV、消息队列、数据库或调度器。

## 1. 目录

```text
code/shiguang/track-b/b04/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff（版本与 b01/b03 对齐）
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成事件与延迟标签（固定 seed=5201；不是数据集）
├── registry.py          # 特征定义与注册表（声明式 + 校验）
├── features.py          # 离线批量与在线增量两条计算路径（同一组定义）
├── online_store.py      # 内存在线存储（KV + TTL + 缺失/过期回退 + 快照日志）
├── consistency.py       # 离线 vs 在线一致性检查与偏差注入
├── point_in_time.py     # as-of 联结 vs 最新快照联结、泄漏检查、特征 AUC 对照
├── metrics.py           # 公共评测包只读别名加载 + 本地 LogLoss 补充
├── online_learning.py   # 在线 SGD vs 周期批量重训（延迟标签配预测时快照）
├── main.py              # CLI：platform / skew / pit / online / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、注册表、双路径、一致性、时点、在线学习、CLI、边界
├── REPORT.md            # 构造示例评估与风险说明（含本机复跑读数）
├── RUNS.md              # 实际跑过的命令与结果
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成演示/测试夹具，不是数据集**；固定内部 `seed=5201`，不落盘 |
| 规模（区间，不作验收线） | 60 用户、40 商品、5 天；每个用户约 10–30 条事件（click/view，带事件时间）；每用户 12 个样本（`sample_time`、延迟 1–8 小时的 `label_time`、0/1 `label`）；数量以代码为准 |
| 窗口语义 | 所有特征统一用半开区间 `(t - window_seconds, t]`：事件时间 `<= t` 且 `> t - window`；离线批量与在线增量默认同口径 |
| 特征定义（3 条，合成演示） | `user_click_count_6h`（user，6h，click，default 0，ttl 12h，streaming）；`user_event_count_24h`（user，24h，click+view，default 0，ttl 24h，batch）；`item_click_count_6h`（item，6h，click，default 0，ttl 12h，streaming） |
| ID 与登记 | 泛化顺序 ID（`U001`/`P001`/`E000001`/`S000001`），不使用已登记教学集的 ID 前缀；不进入 `docs/case-shiguang.md` |
| 与公共模块 | `roc_auc_score` 只读复用 `code/shiguang/common/evaluation/metrics.py`（沿用 b03 的按路径别名加载 `common_eval_metrics` 做法，不复制、不改写）；**公共包未提供 LogLoss**，在 `metrics.py` 本地按交叉熵口径补充（概率裁剪到 `[1e-12, 1-1e-12]` 防 log(0)） |
| 一致性检查范围 | 只做同一特征定义下离线批量值与在线增量/在线存储值的对比、偏差注入（window/default/timezone）与修复复验；**不覆盖** PSI、分布漂移监控与完整告警体系（留后续风控/监控章） |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不实现 PSI/漂移监控/告警体系、真实特征平台、流处理引擎、在线 KV、数据库或调度器；不调用真实服务/API/GPU/联网；L3 仅正文地图 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b04
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b04
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 4. 命令与预期输出

```powershell
python main.py check
python main.py platform
python main.py skew
python main.py pit
python main.py online
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；本机已实跑见 `RUNS.md`）：

- 所有子命令都会把 JSON 打印到终端；`platform`/`skew`/`pit`/`online` 默认同时写入 `out/<子命令>.json`（`--out` 可改路径），`check` 默认只打印、`--out` 才写文件。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`registry_valid`、`has_events_and_samples`、`id_prefix_ok`、`baseline_consistency_perfect`、`window_skew_detected`、`default_skew_detected`、`as_of_leak_free`、`online_snapshot_pairing_ok`、`online_learning_runs` 全为 `true`；输出含“不是数据集”声明。
- `platform`：写 `out/platform.json`；`registry` 含 `n_features`（3）、`features` 名称列表与 `validation_errors`（空）；`n_events=944`、`n_queries=720`（本次合成数据）；`sample_offline`/`sample_online` 为第一条查询的两条路径特征值；`consistency` 含 `checks`（2160）、`consistent`（2160）、`mismatches_count`（0）、`consistency_rate`（1.0）。
- `skew`：写 `out/skew.json`；`summary` 含 `baseline`（一致率 1.0）、`fixed`（无偏差复验，应回到 1.0）、`window`/`default`/`timezone`（不一致数 > 0、一致率 < 1.0）；`detail` 为 `window` 偏差注入的前 20 条不一致样例（`row`、`feature`、`offline`、`online`，超 20 条时 `mismatch_samples_truncated=true`）；`details` 按 `window`/`default`/`timezone` 分别给出一致率、不一致数与样例。初稿实跑 `summary`：baseline 1.0（0）、window 0.3778（1344）、default 0.6810（689）、timezone 0.7671（503）；`details` 为第 1 轮新增、`fixed` 为第 2 轮新增，**需重跑 `python main.py skew` 后才出现在 `out/skew.json`**（旧 `out/` 文件是运行时生成产物，以重跑为准；`out/` 不入 git）。
- `pit`：写 `out/pit.json`；`leak.n_samples=720`、`samples_with_future_events=689`、`as_of_future_leaks=0`、`as_of_leak_free=true`、`naive_value_changed=1524`；`feature_auc` 含 `feature=user_click_count_6h`、`n_samples=720`、`positive_rate≈0.3486`、`as_of_auc≈0.5483`、`naive_auc≈0.5620`（只作构造演示，差异不作平台结论）。
- `online`：写 `out/online.json`；`results` 两行：`online`（`n_samples=720`、`update_count=660`、`auc≈0.5367`、`log_loss≈0.6506`）与 `periodic`（`update_count=44`、`auc≈0.5057`、`log_loss≈0.6579`），各含 `snapshot_check`（`snapshot_pairing_ok=true`、`violations=0`）；`update_count` 计实际发生的更新（online 为每条到达标签一步 SGD，periodic 为每满 15 条已到达标签重训一次）。为什么是 660 和 44：720 个样本里有 60 条标签晚于最后一个样本时点才到达，回放结束前未用于更新，只剩 660 条可用于更新；周期重训 660 / 15 = 44 次。读数只作本机复跑演示，不报模型优劣。
- `pytest`：`tests/test_b04.py` 13 条通过；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。初稿实跑为 13 passed、6 skipped（当时 `practice.py` 有 6 个 TODO）；第 1 轮改为 5 个 TODO 后，**预期 13 passed、5 skipped，待本机复跑确认**。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共评测指标只读复用 `code/shiguang/common/evaluation/metrics.py`：按文件路径以别名 `common_eval_metrics` 加载 `roc_auc_score`；本目录不复制、不改写公共包，也不往公共包新增代码。公共包未提供 LogLoss，本目录 `metrics.py` 按二分类交叉熵补充并在文件头与本节注明“公共包未提供，本目录补充”。
- 本机已实跑（2026-12-24，Windows `.venv` Python 3.12，CPU-only，离线）：依次运行 `python main.py check`、`python main.py platform`、`python main.py skew`、`python main.py pit`、`python main.py online` 五个子命令，退出码均为 0；`pytest` 13 passed、6 skipped（初稿 `practice.py` 有 6 个 TODO）；`ruff check .`、`ruff format --check .`、`compileall -q .` 通过（详见 `RUNS.md`）。第 1–2 轮修改（`main.py` 的 `_emit`/`skew fixed 与 details`、`practice.py` 改为 5 个 TODO、`point_in_time.py` 措辞、`online_learning.py` docstring）后，**命令与测试待本机复跑**：预期 `pytest` 13 passed、5 skipped，`out/skew.json` 重新生成后含 `summary.fixed` 与 `details`；`quarto render book/track-b`、浏览器深浅图/Mermaid 目检、macOS/Linux、CI 仍标未验证。
- 本章 §1 保持通用推荐/特征平台工作日场景；不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。
