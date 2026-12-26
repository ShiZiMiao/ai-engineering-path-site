# C4 review record

> 状态：第 4 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-c`（见 `RUNS.md`）。

## 第 3 轮修改（本轮）

按主编审核与读者试读意见（P0 × 1、P1 × 1）修改：

1. **练习 3 改输入键而非派生输出**（wrapper 必做 3 与生成章必做 3）：改为「改成本夹具的 `utilization`（看成本变化）或容量夹具的 `avg_output_tokens`/`p95_output_tokens`（看实例数与 `used_ratio` 变化），若想观察容量 `used_ratio` 则改 `target_rps` 或 `tokens_per_second` 再看 `used_ratio` 变化」；body §3 末句（生成章 §3 第 110 行）同步补「成本夹具改 `utilization`；容量夹具改 `target_rps`、`tokens_per_second`（看实例数与 `used_ratio` 变化）或 `avg_output_tokens`/`p95_output_tokens`」。
2. **`--keep-overload` 与单阶段命令分开写**（wrapper 必做 6 与生成章必做 6 第 275 行、`c04/README.md`）：单阶段命令一句；另起一句「若想继续用 `--mode overload` 且保留手工改动，另跑 `python serving_drill.py --mode overload --keep-overload`（只读已有副本、不重新生成）；`--keep-overload` 只在 `--mode overload` 下生效，不要与 `--mode run` 混用」。

## 第 2 轮小修

按审核方遗留意见（P1 × 3）修改：

1. **三个比率分开命名**（body §3 与生成章 §3）：把容量复核里的 `used_ratio` 写成「token 利用率（`used_ratio`）= 常态需求 ÷ 聚合能力」（0.5）；表 @tbl-inf-3-capacity「在途并发」行把原来的「利用率 0.25」改为「并发占用率（`usage_ratio`）= 4 ÷ 16 = 0.25」；成本段落的 `utilization` 仍称利用率（成本输入）。wrapper 必做 3 改为「改 token 利用率（`used_ratio`）或输出长度一档」。
2. **capacity 的键作用分开写**（body §6 与生成章 §6、wrapper 必做 6、`c04/README.md` 副本表）：「改 `tokens_per_second` 改变所需实例数；改 `max_concurrency` 只改变在途并发判定（聚合并发上限 = 并发上限 × 实例数），不改变所需实例数。」
3. **单阶段重跑命令与不覆盖开关**（wrapper 必做 6、`c04/README.md`、`serving_drill.py`）：写明改完副本用 `python serving_drill.py --mode run --stages capacity --capacity out/overload/capacity_overload.json`（config/degrade/cost 类推，cost 用 `--cost out/overload/cost_no_sensitivity.json`）单阶段重跑，不要重跑 `--mode overload`；`serving_drill.py` 新增 `--keep-overload`（复用 `out/overload/` 已有副本、不重新生成，缺副本报输入错误退出 2）与 `existing_overload()`；`tests/test_c04.py` 新增 `test_overload_keep_existing_preserves_hand_edits`、`test_existing_overload_missing_copies_raises`；README 预期输出补 `--keep-overload` 一行。

## 第 1 轮修改

按主编审核与读者试读意见逐条修改：

1. **§3 余量/表格/CLI 三套口径**（body §3）：区分“余量比例（场景输入 `headroom_ratio`=0.3）”与“实际预留比（`reserved_ratio`=实际预留 ÷ 常态需求=1.0，因向上取整）”，补“利用率（`used_ratio`=常态需求 ÷ 聚合能力=0.5）”，表改“峰值需求 / 所需实例数 / 实例聚合与复核”，与 `capacity` 输出字段一一对应。
2. **§3 成本口径**（body §3）：写明 `tokens_per_second` 是单实例有效输出吞吐、成本按输出 token 计（不含输入/prefill），与托管 API 比价须折算相同输入/输出形状；表格补一行示例取值（12、1、2、0.5、800、720、1,000,000 → ≈8.33 元/百万输出 token）。
3. **§3 算例输入数字**（body §3 表 @tbl-inf-2-cost / @tbl-inf-3-capacity 与段落）：补全示例参数（2.0、0.3、400/700、800、并发 8、平均延迟 2 秒；P95 档 1820→3 实例；在途并发 4 vs 16），练习 3 写明“用 §3 给出的示例参数（夹具同值）复算”。
4. **§5 配置表 JSON 键与就绪字段**（body §5 @tbl-inf-6-config）：列为 JSON 键 / 类型与示例取值 / 约束 / 对应检查，补 `ready_timeout_s`、`expected_load_time_s` 与 `readiness_timeout_vs_load`、`queue_limit`、`retry_budget_vs_timeout`、`placeholders`、`metric_fields` 的 skip 语义。
5. **§6 与练习 6 过载副本对应关系**（body §6 与 wrapper 必做 6、`serving_drill.py prepare_overload` docstring、`c04/README.md`）：写明四个副本各管一个子命令（`config_overload.json`→`config`、`capacity_overload.json`→`capacity`、`degrade_overload.json`→`degrade`、`cost_no_sensitivity.json`→`cost`）及改哪个键影响哪项判定。
6. **§2 端到端公式**（body §2）：正文改为“TTFT 加上（输出 token 数 - 1）乘 TPOT”，与指标表一致，并说明 N 个 token 有 N-1 个间隔、单 token 时为 TTFT。
7. **§4 select 质量门**（body §4）：改为按所选量化选项是否在 FP8/INT8/INT4 清单标 `quality_gate`：FP16 为 `not_required_by_quantization_choice`（基线），FP8/INT8/INT4 为 `required` 并附 `quality_gate_ref`；托管 API `quantization=not_applicable`、`quality_gate=not_required_by_quantization_choice`，版本变化须按评测协议复测；wrapper 必做 7 同步。
8. **wrapper §1**：补“就绪等待与加载时间预期”、过载副本对应一句。
9. **生成章 `book/track-c/04-inference-optimization.qmd`**：同步以上全部改动；共享段与 `body.qmd`、wrapper 头尾分别整段一致（md5 已核对）。

## 意图

为方向 C 第 4 章（C4）《部署与推理优化》维护 C 册 wrapper `book/common/inference-deploy/wrapper-c.qmd`、生成章 `book/track-c/04-inference-optimization.qmd` 与 C 册专属 `code/shiguang/track-c/c04/`（串场演练、过载演练、练习与测试）。公共核心正文 `body.qmd` 与共享代码 `code/shiguang/common/inference-deploy/` 由公共源任务产出，本任务只读复用。

## 改动

- 新增 `book/common/inference-deploy/wrapper-c.qmd`：YAML `crossref`、H1 `# 部署与推理优化`、一行层级摘要 + 折叠 callout、§1“这份工作的真实一天”（文字场景，无专属图）、固定收束句、共享标记占位、章末练习与验收（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 / 用时 / 下一章问题 / 主流做法）。
- 由 `scripts/build_track_common.py` 组装生成 `book/track-c/04-inference-optimization.qmd`（共享段来自 `body.qmd`，不手改）。
- 新增 `code/shiguang/track-c/c04/`：`serving_drill.py`（`run`/`overload` 两模式，只读调用公共六个子命令、`out/overload/` 副本构造、0/1/2 退出码）、`practice.py`（4 个 TODO）、`tests/test_c04.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`。
- `book/track-c/_quarto.yml` 与 `book/track-c/index.qmd` 加入 C4 供本地预览（不改主 `book/_quarto.yml`、`_quarto-publish.yml`，不写 `published.txt`）。

## 我跑了什么

- 本轮起草环境未获 Python/pytest/ruff/quarto 执行授权，命令**未运行**；仅用 `grep`/`sed`/`stat` 做静态核对：wrapper 结构与共享标记、H1、收束句、方向名/裸章号/手写图表号/内部案例编号扫描、§1 与章末块 CJK 估算（grep 口径 `[一-龥]`）、公共 `body.qmd` 与 `contract.json` 字段对照。
- 待调度方实跑：`python scripts/build_track_common.py` 与 `--check`、`check_track_common.py`、`check_merged_numbering.py`；`code/shiguang/common/inference-deploy/` 与 `c04` 的 `pytest`/`ruff`/`compileall`；`serving_drill.py` 两模式；`quarto render book/track-c`。

## 我查了什么

- 公共 `body.qmd` 与 `code/shiguang/common/inference-deploy/` 的六个子命令、`contract.json`、夹具字段（`baseline` P50/P95 与超时率、`cost` 公式与敏感性、`capacity` 实例数与并发、`config` 约束、`degrade` 四级阶梯与质量门、`select` 三场景）。
- 公共 `tests/test_inference_deploy.py` 断言口径，用于核对 `serving_drill` 汇总与 `practice` 期望值。
- C3 的 wrapper、README、RUNS、CHECKLIST 写法，保持术语、路径与退出码口径一致（含 `ok_with_skip` 退 1）。

## 发现

- 公共源 `body.qmd` 与共享代码在起草期间并行落地，`book/common/modules.json` 的 `inference-deploy` 条目与公共 `RUNS.md`/`CHECKLIST.md`/`review-record.md` 由公共源任务补；本任务不改 `modules.json`、不改 `body.qmd`。
- `degrade` 契约中 `async_or_cache` 触发条件为三项同时达到；过载副本只超队列阈值时只触发 `queue_wait`，与公共 `degrade` 逻辑一致。

## 结论

wrapper、生成章与 `c04` 代码按任务书口径完成；静态自查通过，命令与 render 结果待调度方实跑回填。

## 残余风险

- `ruff format --check .` 可能需一次 `ruff format .` 对齐格式细节。
- `body.qmd` 由公共源任务持续修订时，生成章需重跑 `build_track_common.py`，不能手改共享段。
