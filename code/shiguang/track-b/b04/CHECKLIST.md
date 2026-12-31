# B4 自检清单

> 合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 初稿由作者环境起草；2026-12-24 本机实跑通过（结果见 `RUNS.md`）；**第 1–2 轮修改**（`main.py` `_emit`/`skew fixed 与 details`、`practice.py` 改为 5 个 TODO、`point_in_time.py` 与正文/图措辞对齐、`online_learning.py` docstring）后，命令、测试与 `quarto render` 待本机再次实跑。

## 正文与图片

- [x] 正文 `book/track-b/04-feature-platform.qmd` 已创建：YAML `crossref`、H1 `# 特征平台与实时特征`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B4-1 特征平台、离线/实时特征与特征存储；C-B4-2 训练-服务一致性与样本时间旅行；C-B4-3 在线学习与实时模型更新；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b4-1-feature-platform-flow-{light,dark}.svg`、`fig-b4-2-point-in-time-join-{light,dark}.svg`；正文写 `assets/images/b04/...` 并成对引用；在线学习更新循环用 Mermaid `{mermaid}` 放 §5；不加第 3 对、不做动画
- [x] §1 只写通用推荐/特征平台工作日场景，不写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、不写行数/seed/读数；§1 结尾不写“公共源”或“公共核心”措辞
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集；不写“显然/易得/众所周知”
- [x] 不展开 B5 推荐模型进阶/向量召回/负样本采样、B6 搜索/LTR、B7 广告与校准/竞价、B8 风控与 PSI/特征稳定性、B9 A/B 与因果、B11–B14 部署/推理/监控/合规；一致性检查边界写一句“PSI、特征分布漂移监控与完整告警体系留后续章”
- [x] 正文概念簇/表格自动编号用 `@fig-`/`@tbl-`，不手写图表号；正文相对项目根写 `assets/images/b04/...`

## 代码与文档

- [x] `code/shiguang/track-b/b04/`：`data.py`（合成事件与延迟标签、`seed=5201`、泛化 ID）、`registry.py`、`features.py`（离线批量 + 在线增量）、`online_store.py`（KV+TTL+回退+快照日志）、`consistency.py`（离线 vs 在线 + 偏差注入）、`point_in_time.py`（as-of vs 最新快照联结、泄漏检查、AUC 对照）、`metrics.py`（公共包只读别名加载 + 本地 LogLoss）、`online_learning.py`（在线 SGD vs 周期批量重训，延迟标签配预测时快照）、`main.py`、`practice.py`（5 个 TODO）、`tests/`（13 条主测试 + 5 条练习 skip）、README/REPORT/RUNS/CHECKLIST/review record
- [x] 公共指标只读复用沿用 b03 的只读别名加载方式（`common_eval_metrics`），不复刻源码、不改 `code/shiguang/common/evaluation/`；LogLoss 在 `b04` 本地实现并在 README 注明“公共包未提供，本目录补充”
- [x] 一致性检查只做离线批量值与在线增量/在线存储值对比、偏差注入与修复复验；不含 PSI、漂移、告警体系
- [x] L1/L2 不引入流处理引擎、特征平台、在线 KV、消息队列、数据库或调度器；不引入 PyTorch；不调用真实 API/GPU/联网；无 Docker
- [x] L3 只放类别地图、官方入口与风险，标“未验证”，不写云厂商/平台产品结论
- [x] 合成数据与文档统一标“合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；不用已登记教学集 ID 前缀；不新增数据登记条目；不改 `docs/case-shiguang.md`
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`docs/`、`pipeline/`（`book/track-b/_quarto.yml` 仅本地预览加入本章）

## 本机实跑（初稿，2026-12-24）

- [x] `python main.py check` / `platform` / `skew` / `pit` / `online`（退出码 0）
- [x] `python -m pytest -q`（13 passed、6 skipped；第 1 轮后练习改为 5 个 TODO → 待复跑确认 13 passed、5 skipped）
- [x] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [x] `scripts/count_cjk.py book/track-b/04-feature-platform.qmd`（初稿 8220，≤ 8,300）

## 待本机复跑（第 1–2 轮修改后）

- [ ] `python main.py check` / `platform` / `skew` / `pit` / `online`（确认 `skew` 新增 `summary.fixed` 与 `details`、`_emit` 同时打印与写文件；`out/skew.json` 待重新生成）
- [ ] `python -m pytest -q`（预期 13 passed、5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/04-feature-platform.qmd`（第 1–2 轮修改后需复测，正文目标 8,000、上限 8,300）
- [ ] `quarto render book/track-b`（本章加入 `_quarto.yml` 后本地预览）与深浅图/Mermaid 目检；确认表 `tbl-b4-1`–`tbl-b4-4`、`@fig-b4-1`/`@fig-b4-2`/`@fig-b4-3` 正常解析；`fig-b4-2` 已改为“最新快照联结”措辞
