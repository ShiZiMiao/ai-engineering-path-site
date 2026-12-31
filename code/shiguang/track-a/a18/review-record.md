# A18 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 待调度方在 `code/shiguang/track-a/a18/` 实跑后回填命令、结果、退出码、未验证项与日期；本节当前留空占位。

## 意图

为方向 A 第 18 章（A18）《增长：埋点、反馈闭环、灰度》新增独立章 `book/track-a/18-growth-telemetry-gray.qmd`、2 组浅/深 SVG 与离线教学代码 `code/shiguang/track-a/a18/`；不走公共源，不改 `book/common/`、公共代码、A1–A17（含 A17 正文）与 `docs/case-shiguang.md`。

## 改动

- 新增 `book/track-a/18-growth-telemetry-gray.qmd`：YAML `crossref`、H1 `# 增长：埋点、反馈闭环、灰度`、轻量章首 + 折叠 callout、§1“这份工作的真实一天”（承接 A17 章末问题）、§2–§8 正文、§9 L3 地图、章末练习与验收（必做 8 / 选做 3 / 挑战 2 / 验收 L1/L2 / 自检 8 题 / 用时 / 下一章问题 A19 / 主流做法）。
- 新增 `book/track-a/assets/images/a18/`：`fig-a18-1-growth-loop-{light,dark}.svg`、`fig-a18-2-rollout-guardrail-{light,dark}.svg`（2 组浅/深，无动画）。
- 新增 `code/shiguang/track-a/a18/`：`data.py`、`tracking.py`、`metrics.py`、`feedback.py`、`rollout.py`、`main.py`、`practice.py`、`fixtures/`、`tests/test_a18.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`DATA_CARD.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 预览挂载：按 A17 先例更新 `book/track-a/_quarto.yml`、`book/track-a/index.qmd`、`.github/workflows/track-a.yml`（仅预览/CI），新术语加入 `GLOSSARY.md` 标 A18 归属；未动主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`，未改案例圣经，不发布。
- 第 1 轮修改（按主编与试读意见）：① §3 事件名改为“名词_动作”；② 去向统一为三类（可入看板/隔离/丢弃），删除不存在的“告警”，SVG 步骤 2 同步，`cases` 输出加 `destination`、新增 `dedup_cases` 重复 `event_id` 用例，夹具改名 `unsupported_and_pii`；③ 事件契约加可选 `request_id`/`trace_id`（`tracking.CONTRACT`、`data.py` 生成事件、`tbl-a18-2-tracking`），并校验可选字段类型；④ 同步修订 A17 5 处与 `GLOSSARY.md` 1 处 A18 边界措辞（不展开实验设计），与 A18 口径一致；⑤ `run` 显式传 `window_start=BASE_TIME`，`funnel_metrics` 增加 `window_end`/`events_outside_window`，口径卡写明反馈闭环不设时间窗；⑥ `resolved` 不算处理中、`overdue_open` 只算 `new`/`triaged`/`in_progress`，必做 3 改为跑 `run` 看 `overdue_open`；⑦ 事件字典表加字段类型/触发时机/用途列；⑧ §8 代码片段与 `rollout.py` 同段实现；⑨ 删除无实际切分的 `split_seed`（`data.py`/`summary`/文档/测试）。
- 第 2 轮修改（前置检查）：`metrics.py` 的 `funnel_metrics` 返回值里重复的 `"window_seconds"` 字典键删除（删去 `"window_start": start,` 之后重复的 `"window_seconds": window_seconds,` 一行），修复 `ruff check` 的 F601；工程门待调度方实跑。
- 评审后小修：`practice.py` 的 `validate_event` docstring 改为“required 与 optional 字段类型不符均报 `field_type_mismatch`（optional 字段出现时才校验）”，`tests/test_practice.py` 补 `{**good, "request_id": 123}` → `["field_type_mismatch"]` 断言；正文 L1 命令链与 L1 验收补上 `run`（`data`/`cases`/`run`），必做 4 同步，使必做 3 的 `run` 不再超出 L1 层级说明。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**；仅静态核对与人工走查：
  - 截图不适用；SVG 用与 A17 相同的浅/深配色与 `viewBox` 结构；`fig-cap`/`fig-alt` 齐全；浅/深图均单独成块。
  - 逐段核对正文引用的 `@fig-`/`@tbl-` 标签与定义一一对应。
  - 静态走查 `data.py`→`tracking.py`→`metrics.py`→`feedback.py`→`rollout.py`→`main.py` 的导入、函数名与字段名一致；`fixtures/` 与 `README.md` 命令、预期输出一致；`practice.py` 4 个 TODO 与 `tests/test_practice.py` 断言口径一致。
  - 静态核对：正文不写内部案例编号、方向名、裸章号、手写图表号；不出现“实验设计见 A18”；§4 不写复盘步骤与作品集结构；不 import A17 或 A11–A16 目录；不出现 A17 夹具文件名与路径。

## 我查了什么

- 核对裁决口径：A/B 实验设计只做“灰度 ≠ A/B 实验”“观察性看板 ≠ 因果”短对照并回链基础册第 25 章、B9/B10；A17 管版本发布可控 / A18 管增长侧放量与护栏决策；回滚只沿用“关开关、切版本指针、追加审计事件、写复盘记录”口径并只读字段；夹具自持、不登记案例圣经；A19 只用叙事素材回链。
- 核对事件与口径：事件契约 4 个事件、固定原因码顺序、`event_id` 去重、事件时间/处理时间、PII 拒绝；口径卡 4 张、切片下限 10、无数据返回 `None`；反馈分类法/状态流/SLA/去重合并/闭环率；灰度阶段 `stage_1`(10%,all) → `stage_2`(30%,new) → `stage_3`(100%,all)，分桶命名空间 `a18:`。
- 核对数据边界：`data.py` 固定 seed 3081（本章不做切分，无 `split_seed`），ID 前缀 `XE/XF/XG/XS/XD`（不用 `DA/PA/BU/BI/LE`），`source=synthetic`、`license=教学示例`；未新增数据事实、未改 `docs/case-shiguang.md`；第 1 轮修改后按主编裁决同步修订了 `book/track-a/17-product-release-assistant.qmd` 的 A18 边界措辞。
- 核对篇幅：以 `count_cjk.py` 实跑为准（未运行，待回填）；按章节预算静态控制。

## 发现与已知限制

- 沙箱未执行命令，`pytest`/`ruff`/`compileall`/`quarto render` 与字数统计待调度方实跑回填。
- 真实埋点 SDK/分析平台/工单/灰度平台/监控平台属 L3 地图，未实现、未验证。
- 截图为人工检查项，未在浏览器中目检双主题渲染。
- A17 与 `GLOSSARY.md` 的“实验设计归 A18”措辞已在第 1 轮按裁决同步修订为 A18 边界口径（不展开实验设计）；A17 其余正文未动。

## 结论

改动口径已在正文、SVG、a18 代码、夹具、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
