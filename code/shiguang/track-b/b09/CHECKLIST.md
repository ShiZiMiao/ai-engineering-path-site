# B9 自检清单

> 合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 本章沙箱未授予执行权限，**命令未实跑**；以下为自检记录，实测项待调度方回填 `RUNS.md`。

## 裁决落实（辅助编辑四条）

- [x] 裁决 1：DID（含预趋势检查）与双模型 uplift 留在 L2；ITS 与倾向得分 IPW 标为 L1 概念层 + L3 选做，不进 L2 统一验收、必做练习与主测试；`causal.py` 只实现 DID/预趋势/朴素比较；`check` 的 `no_its_or_ipw_in_main` 断言主线无这两个函数。
- [x] 裁决 2：`b09` 使用独立运行时合成夹具（`GEN_SEED=9101`、前缀 `XU`/`XR`/`XO`），不复用/不修改案例圣经第 25 章预演与 P5-B 模拟 A/B；测试断言 `not_case_bible_fields`、`seed_not_case_bible`；不改 `docs/case-shiguang.md`。
- [x] 裁决 3：决策状态按判定顺序固定 5 个 `invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`，判定顺序 SRM → 护栏 → 不显著 → 低于阈值 → 待长期确认；其中 `not_significant`、`significant_below_threshold`、`guardrail_regression` 沿用基础册第 25 章同名，`invalid_srm`、`ship_pending_long_term` 新增；不输出 `ship`、不设 `ship_pending_guardrail`（与第 25 章预演 `ship_pending_guardrail`/`ship` 口径不同，正文 §3 已说明）；护栏字段 `negative_feedback` 标“合成教学字段”；`DECISION_STATES` 与 `decision.order` 同序，代码、README、REPORT、测试一致。
- [x] 裁决 4：正文首次交代数据口径处只补一句“本章使用独立运行时合成夹具，不复用基础册第 25 章预演的字段、seed 与读数”；首屏不写、章末不复述、不写内部编号。

## 正文与图片

- [x] 正文 `book/track-b/09-ab-experiment-causal.qmd`：YAML `crossref`、H1 `# A/B 实验与因果`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§7、L3 地图、章末练习/验收/自检/用时/下一章问题
- [x] 概念预算固定 3 簇：C-B9-1 实验设计与分流正确性；C-B9-2 样本量、功效与结果解读；C-B9-3 因果入门与 uplift 建模；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b9-1-experiment-pipeline-{light,dark}.svg`、`fig-b9-2-causal-methods-{light,dark}.svg`；正文写 `assets/images/b09/...` 并成对引用；实验结论到线上验证闭环用 Mermaid `{mermaid}` 放 §5；不加第 3 对、不做动画
- [x] §1 用“疑似/建议/教学假设”口径，拾光集市只作背景，不新增平台实验、分流规则、指标或数字；不写内部案例编号、行数/seed/读数
- [x] 内容边界按定稿 §3.4 第 9 条；只回链不重推基础册第 22/25 章与前八章同层内容；下一章统一写《业务指标与实验体系》
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`；正文不写方向名/裸章号/内部案例编号；不写“模型回归评测”；不写“显然/易得/众所周知”；正文只在说明与第 25 章口径差异时提到 `ship_pending_guardrail`/`ship`
- [x] `book/track-b/_quarto.yml` 仅本地预览加入本章；未改主 `book/_quarto.yml`、未发布、未写 `published.txt`
- [x] `GLOSSARY.md` 补 B9 术语与边界说明（决策状态口径与第 25 章差异已写清）
- [x] 第 1 轮修改（8 条主编 + 3 条试读）：决策状态口径、`clean_units` 0.026 vs 0.030、`metrics.py` 分工、REPORT `OBS_VIOLATION_POST=0.12`、四类单位/平均处理效应/异质效应/ITS/倾向得分定义、§8 主流做法固定句、L1 必做 4 `python main.py check` 与 L1 验收/用时对齐、验收“本章与前八章”改写、自检参考思路同步；详见 `review-record.md` 第 1 轮修改
- [x] 第 2 轮修改（4 条试读/主编）：`causal` 新增 `naive_strata` 输出合并/分层反转（`reversal=true`）并加 `check` 的 `causal_naive_strata_reversal`，正文 §3/§6/必做 5 指向该输出（`experiment` 的 `strata`/`segments` 注明 `reversal=false`）；DID 平行趋势白话定义与预趋势检查说明；倾向得分“可观测混杂充分”“模型设定”白话解释；`DECISION_STATES` 调整为判定顺序并同步测试与文档

## 代码与文档

- [x] `code/shiguang/track-b/b09/`：`data.py`、`stats.py`、`design.py`、`experiment.py`、`causal.py`、`uplift.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0`；不引入 pandas/scipy/statsmodels/DoWhy/EconML/CausalML/scikit-learn/PyTorch、实验平台 SDK 或外部服务
- [x] 公共包只读复用：`code/shiguang/common/evaluation/intervals.py` 以别名 `common_eval_intervals` 加载 `wilson_interval`；不复制、不改写公共包
- [x] 合成夹具与文档统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；README 写 `GEN_SEED=9101`、`AA_SEED=9121`、前缀 `XU`/`XR`/`XO` 与“按开头连续字母前缀判定”规则

## 本机实跑（待调度方实跑）

- [ ] `python main.py check` / `power` / `aa` / `experiment` / `causal` / `uplift`
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/09-ab-experiment-causal.qmd`（本机粗算正文约 8,294，以脚本为准）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检
- [ ] CI（`track-b.yml`）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）待发布阶段；未实跑前标“未验证”
