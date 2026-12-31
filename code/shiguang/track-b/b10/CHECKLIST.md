# B10 自检清单

> 合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 写作环境未实跑命令；以下自检为静态阅读记录，工程门结果请读者或调度方复跑后回填 `RUNS.md`。

## 裁决落实（六条）

- [x] 裁决 1：5 个 `decision_state` 沿用上一章且不改名、不输出 `ship`；`long_term_status` 独立为 `pending`/`stable`/`decayed`（`report.LONG_TERM_STATUSES` 与 `longterm.LONG_TERM_STATUSES`），与 `decision_state` 并列、不计入 5 个状态；`XP0001` 是 `ship_pending_long_term` + `decayed` 样例，`decision_state` 不变，报告与治理输出“长期衰减，转复核/回退/复盘行动项”。
- [x] 裁决 2：治理只做规则层（登记、分层互斥/正交、配额、生命周期、缺报告/超期归档、报告生成）；`§6` 用一句“分流哈希、SRM/AA、样本量与统计检验见上一章”回链，不重做；代码未引入分流库或平台 SDK。
- [x] 裁决 3：只做描述性拆解；§3 标题与正文首现写“指标拆解 / 描述性归因（Metric Decomposition）”，括注“描述性，不是因果”；结论明写“不是因果”；未出现“自归因”、因果推断、增量模型、uplift 或倾向得分推导。
- [x] 裁决 4：§2/§1 与 `@tbl-b10-1` 只用通用教学抽象结构（“成交额类 = 流量 × 转化率 × 客单价”），不写“拾光集市的北极星/指标树”，不借用案例圣经“已完成订单成交额”口径与读数。
- [x] 裁决 5：§5 只列指标层五类原因；PSI 与特征/分数漂移一句回链上一章风控，告警、SLO、事故复盘一句留给《监控与 MLOps》。
- [x] 裁决 6：`data.py` 写死 `GEN_SEED = 10101`、`PREFIXES = ["XM", "XD", "XH", "XP"]`；测试断言前缀 token 集合恰为这 4 个、与已登记及 `XU`/`XR`/`XO` 不交、seed 不在已登记 seed 中。

## 正文与图片

- [x] 正文 `book/track-b/10-business-metrics-experiment.qmd`：YAML `crossref`、H1 `# 业务指标与实验体系`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§9、L3 地图、章末练习/验收/自检/用时/下一章问题
- [x] 概念预算固定 3 簇：C-B10-1 业务指标树与口径；C-B10-2 指标看板、长期效应与数据质量；C-B10-3 实验体系与治理；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b10-1-metric-system-loop-{light,dark}.svg`、`fig-b10-2-metric-triage-decision-{light,dark}.svg`；正文写 `assets/images/b10/...` 并成对引用；看板→报告→长期观察→复盘闭环用 Mermaid `{mermaid}` 放 §4；不加第 3 对、不做动画
- [x] §1 用“教学假设/合成夹具”口径，拾光集市只作背景，不新增平台指标、口径、阈值或数字；不写内部案例编号、行数/seed/读数
- [x] 内容边界按定稿 §3.4 第 10 条；只回链不重推基础册第 22/25/29/34/36/58 章与前九章同层内容；下一章统一写《Docker、Linux 与上线部署》
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`；正文不写方向名/裸章号/内部案例编号；不写“模型回归评测”；不写“显然/易得/众所周知”
- [x] `book/track-b/_quarto.yml` 仅本地预览加入本章；未改主 `book/_quarto.yml`、未发布、未写 `published.txt`
- [x] `GLOSSARY.md` 补 B10 术语与边界说明

## 代码与文档

- [x] `code/shiguang/track-b/b10/`：`data.py`、`catalog.py`、`dashboard.py`、`attribution.py`、`longterm.py`、`governance.py`、`report.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0`；不引入 pandas/scipy/statsmodels/scikit-learn/PyTorch、实验平台 SDK 或外部服务
- [x] 公共包只读复用：`code/shiguang/common/evaluation/intervals.py` 以别名 `common_eval_intervals` 加载 `wilson_interval`；不复制、不改写公共包
- [x] 合成夹具与文档统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；README 写 `GEN_SEED=10101`、前缀 `XM`/`XD`/`XH`/`XP` 与“按开头连续字母前缀判定”规则

## 本机实跑（待调度方实跑）

- [ ] `python main.py check` / `tree` / `dashboard` / `attribution` / `longterm` / `governance` / `report`
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/10-business-metrics-experiment.qmd`（第 1 轮后粗算约 8,260，以脚本为准）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检
- [ ] CI（`track-b.yml`）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）待发布阶段；未实跑前标“未验证”

## 第 1 轮修改（待调度方实跑验证）

- [x] 试读 1：§7 实验报告固定结构改为对应 `report` 实际字段（`hypothesis`/`design_summary`/`prechecks`/`metric_calibers`/`decision_state`/`long_term_status`/`caliber_versions_in_window`/`data_sources`/`followups`/`limitations`）；`report.py` 新增 `prechecks`、`data_sources`、`caliber_versions_in_window`、`caliber_cross_version`、`caliber_note`，`metric_calibers` 加 `source`；正文与必做 5 写明按实际字段写报告摘要。
- [x] 试读 2：`longterm.py` 新增 `window_caliber_versions`，观察 vs 实验对照先查窗口口径版本；XP0001/XP0002 跨 v1→v2 标 `not_comparable`、`direction="unavailable"`；XP0005 仍 `comparable`+`consistent`，XP0008 `inconsistent`；`report.py` 对跨口径窗口标 `caliber_cross_version=true`；§4 补“窗口跨口径改版标不可比”，§8 补说明与 `check` 的 `report_cross_version_flagged`。
- [x] 试读 3：`governance.py` 输出 `long_term_actions` 与 `registry[].long_term_action`；§6 写明报告/治理/长期三处输出“长期衰减，转复核/回退/复盘行动项”；README 与 REPORT 同步。
- [x] 试读 4：§10 L3 补官方文档链接（dbt Semantic Layer、OpenFeature、GrowthBook、Apache Superset、Prometheus、OpenTelemetry）；选做 4 与挑战 3 明确读这些链接。
- [x] 试读 5：`dashboard.py` 仅在 `status="ok"` 的干净日检查分母结构变化，缺口/延迟/重复日不再报 `denominator_shift`；§5 与 §8 写明；测试断言 shift_days == [8]。
- [x] 试读 6：§3 补 O/E 含义（基期分子 `O0`、分母 `E0` 等）与乘法树小算例（100×10%×100 → 120×9%×110，三项贡献 +200/−120/+108 = 188）。
- [x] 试读 7：五类原因统一为“口径改版、埋点缺失、埋点重复、延迟上报、样本比例异常（含分母结构变化）”；§5 表 `@tbl-b10-4`、必做 3、自检参考思路一致。
