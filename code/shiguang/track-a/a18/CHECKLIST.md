# A18 检查清单

> 测试夹具，不是数据集；`data/` 为运行时生成的合成测试夹具（事件 `XE…`、反馈 `XF…`、曝光 `XG…`），不是平台真实埋点日志/用户反馈/增长读数，不进入案例圣经。契约、分类法、SLA、切片下限、灰度比例与护栏阈值为示例参数，不是平台规则或 SLO。
> 写作环境未执行命令；以下“待实跑”项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [x] H1 为 `# 增长：埋点、反馈闭环、灰度`，不写章号；正文 `book/track-a/18-growth-telemetry-gray.qmd`；独立章、不走公共源、未改 `book/common/`
- [x] 3 个概念簇（事件埋点契约与数据质量；反馈闭环与指标看板口径；分阶段灰度放量与指标护栏）；§1 真实一天与 §9 L3 地图不计簇
- [x] §1“这份工作的真实一天”承接 A17 章末问题；构造教学场景，不写平台真实读数/日志/增长结论
- [x] §2/§3、§5、§6/§7 边界只写“灰度 ≠ A/B 实验”“观察性看板 ≠ 因果”短对照并回链基础册第 25 章、B9/B10；不写假设/分流/样本量/显著性/因果推断步骤，不写“实验设计见 A18”
- [x] §4 只写反馈闭环机制，不写复盘步骤与作品集结构；章末指向 A19 写“把部署、反馈与证据整理成复盘与作品集”，不写“用户反馈归 A19”
- [x] 2 组浅/深 SVG 放 `book/track-a/assets/images/a18/`，正文写 `assets/images/a18/...` 并用 `{.only-light}`/`{.only-dark}`；不做动画
- [x] 基础册引用带“基础册”前缀；A 册用 A 前缀；跨册 B9/B10/A19 只点名回链；正文不写内部案例编号（§6.x/P5-A/P5-B）、方向名、裸章号、手写图表号
- [x] 数据只用 `a18/data.py` 运行时生成的合成测试夹具（`gen_seed=3081`、`source=synthetic`、`license=教学示例`、ID 前缀泛化 `XE/XF/XG/XS/XD`，不用 `DA/PA/BU/BI/LE`；本章不做切分，无 `split_seed`）；不登记案例圣经、不新增数据事实、不改 §6.33/§6.34；`DATA_CARD.md` 与 README 写“测试夹具，不是数据集、不是平台真实埋点日志/用户反馈/增长读数，不进入案例圣经”
- [x] 夹具自持：`a18` 不引用 A17 目录或夹具文件、不复制 A17 夹具；字段命名对齐 A17 但文件独立
- [x] 夹具标“测试夹具，不是数据集”；阈值/SLA/切片下限/灰度比例/护栏阈值为示例参数
- [x] L1/L2 离线 CPU-only；L3 真实埋点/看板/反馈/灰度平台只给地图并标“未验证、可跳过、不纳入统一验收”
- [x] 回滚只沿用“关开关、切版本指针、追加审计事件、写复盘记录”口径并只读字段；不实现发布门/哈希链；不重跑 A17

## 代码与工程

- [x] `tracking.py`：事件字典（含可选 `request_id`/`trace_id`）、事件名“名词_动作”、`event_id` 幂等去重（重复只计一次）、`event_time`/`processing_time` 与超窗/倒序迟到、PII 字段拒绝、固定顺序原因码；去向只有三类（`accepted`/`quarantined`/`dropped`），无“告警”去向
- [x] `metrics.py`：口径卡（分子/分母/窗口/去重/切片下限/版本）、漏斗/转化（`run` 显式传 `window_start=BASE_TIME`，输出 `events_in_window`/`events_outside_window`/`window_end`）、无数据返回 `None` 而非 0、切片不足只观察、区间如需用标准库最简计数（不引用、不复制公共模块或 A11–A16 共享实现）
- [x] `feedback.py`：固定分类法、状态流 `new→triaged→in_progress→resolved→closed` 与 `wont_fix`/`duplicate`、SLA 与超时未闭环（只算处理中 `new`/`triaged`/`in_progress`，`resolved` 不计）、去重合并留痕、闭环率与未闭环清单
- [x] `rollout.py`：多阶段/分段、确定性分桶命名空间 `a18:`、曝光记录与汇总（无曝光不算分母）、护栏键序、决策固定顺序 数据质量→护栏→主指标、决策输出只到 `expand`/`hold`/`rollback` + 原因码 + 记录字段（开关、版本指针、审计事件、复盘记录）
- [x] `main.py` `data`/`cases`/`run`/`defects`/`rollout`/`check`；退出码 0 仅 `ok`+`expand`、1 `fail`/`hold`/`rollback`、2 参数或输入错误；副本写 `out/`、`data/` 运行时生成，均被 `.gitignore` 忽略
- [x] `practice.py` 4 个 TODO 默认 skip；`tests/test_a18.py` 覆盖生成、契约校验、去重、口径切片、反馈闭环、灰度分桶/曝光、护栏决策、缺陷夹具与 CLI
- [x] 不联网、无 API key、无 GPU、无 Docker；不 import A17 或 A11–A16

## 文档与复跑

- [ ] `python scripts/count_cjk.py book/track-a/18-growth-telemetry-gray.qmd` 正文 ≤ 8,300 CJK
- [ ] `quarto render book/track-a` 通过；`scripts/check_merged_numbering.py` 通过
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）
- [x] `README.md` 从零可复跑，命令按 cwd 写清，含预期输出字段与先红后绿步骤
- [x] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写意图、范围、检查项与残余风险
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、A1–A16、公共模块/公共代码
- [x] 起草交付阶段按 A17 先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml` 的 a18 依赖与循环（预览与 CI，不发布）；新术语进 `GLOSSARY.md` 标 A18 归属
- [x] 第 1 轮修改：按主编裁决同步修订 `book/track-a/17-product-release-assistant.qmd` 5 处与 `GLOSSARY.md` 1 处（A18 边界措辞：不展开实验设计），使 A17/GLOSSARY 与 A18 口径一致；A17 正文其余不动
