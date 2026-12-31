# C2 review record

> 状态：**第 6 轮主编与读者双审通过并收尾（`stage=done`）；工程门与 render 已由调度方实跑（见 `RUNS.md`）**。

## 0a. 第 4 轮小修（本轮）

- 修正 ECE 归属与回链口径：`book/common/evaluation/body.qmd:126,128` 与 `book/track-c/02-evaluation-system.qmd:165,167` 的 §8 目标改为“可靠性图、Brier 见基础册第 29 章 L3，ECE 定义见本节（基础册第 29 章未讲）”；正文保留 ECE 的**绝对差**定义并注明基础册第 29 章未讲 ECE，可靠性图/Brier 回链第 29 章 L3，Platt/Isotonic 基础册只点名并查 scikit-learn；共享包 `calibration` 子命令只作对照、不计入概念簇。
- 章首前置 `:15` 已为“第 29 章（可靠性图/Brier 在 L3）建议补读”，不再声称 ECE 在第 29 章 L3；`wrapper-c.qmd:15` 与 `body.qmd:126` 同步。
- `code/shiguang/track-c/c02/README.md:76` 分工表改为“校准/可靠性图/Brier（回链基础册第 29 章 L3）、ECE（本节定义）……不重复实现，不验收”；`CHECKLIST.md:7` 同步改为“校准/可靠性图/Brier 回链第 29 章 L3，ECE 定义见本章 §8（第 29 章未讲），均不纳入验收”。
- 更正 `review-record.md:12` 上一轮不实的“ECE/Brier 定义与用法只回链第 29 章 L3/scikit-learn”表述，按本轮实际正文重写。
- 未改 `pipeline/`、其他章、主站配置与 `published.txt`。

## 0. 第 3 轮修改（上一轮）

- 删除 `book/common/evaluation/body.qmd:43` 与生成章 `book/track-c/02-evaluation-system.qmd:82` 的悬空引用“推荐/搜索领域指标的深化留给后续专门章节”，改为“推荐/搜索领域指标的深化不在本章展开”。
- 删除 `body.qmd:99` 与生成章 `:138` 的“能保存与加载”（`run_smoke` 实际检查为 `data_contract/config/log/seed_repro/finite_loss` 五项）；训练 smoke test 描述统一为“检查能启动、loss 有限、日志完整、同 seed 能复现”。
- 去掉 `body.qmd:105` 与生成章 `:144` 的内部编排措辞“共享阅读，不计入本章统一验收；是否纳入本册 L2……”，改为“**本节目标（L1→L2）**”，与 C2 必做 5 和 L2 验收“能搭 judge 协议并量一致率/kappa 与偏差”一致。
- L3 边界落到章内：`wrapper-c.qmd:21` 与生成章 `:21` 范围边界展开 C10《微调与对齐实验》（Reward Hacking、安全评测）、C12《推理引擎与量化》（TTFT/TPOT/吞吐性能指标）、C8《预训练数据工程（大规模）》（分布式污染检测）、B9《A/B 实验与因果》（随机分流、样本量、显著性、辛普森悖论）；生成章 `:285` L3 验收同步写清 C10/C12/B9 的内容边界。
- 复现清单口径五处对齐：`wrapper-c.qmd:35` 与生成章 `:35` 的 §1 复现清单补“运行环境”；`GLOSSARY.md` 的“复现清单”条改为七项口径（代码/数据/模型卡/配置与 seed/环境/命令/结果）并按 C2 细化；`CHECKLIST.md:11` 写明 §1/自检/`repro_check.py`（8 字段含 `environment`）/`practice.py`/`GLOSSARY.md` 五处一致。
- 校准层级统一：`body.qmd:126,128` 与生成章 `:165,167` 删“是否纳入本册 L2 以各册 wrapper 与验收为准”“定义见本节”，§8 目标改为“可靠性图、Brier 见基础册第 29 章 L3，ECE 定义见本节（基础册第 29 章未讲）”；正文中校准/可靠性图/Brier 回链第 29 章 L3、ECE 由本节自行定义（基础册第 29 章未讲 ECE）、Platt/Isotonic 基础册只点名并查 scikit-learn；共享包 `calibration` 子命令只作对照、不计入概念簇；与章首前置 `:15`、README `:76`、CHECKLIST `:7` 一致。
- `code/shiguang/track-c/c02/README.md` 退化路径提示去掉“上一轮写的”，改为直接对读者说“注意不要写成 `../common/...`……运行会报 `input_error`、退出码 2”。
- 更正 `review-record.md` 第 2 轮描述中不实的三处（“运行环境与代码一致”“统一为 7 项”“grep 无保存与加载”），本节按本轮实际改动重写结论。

## 1. 意图

为方向 C 第 2 章（C2）《评测体系》落第 1 轮主编写审意见：修正验收/练习与公共代码能力不一致（`pass_all/overall`、污染检查、偏差模式、路径）、悬空引用与前置、复现清单口径、smoke test 描述、ECE 定义、术语统一（评测集）、GLOSSARY 登记、L2/L3 边界与校准回链、c02 文档失实。公共核心在 `book/common/evaluation/body.qmd`，wrapper 在 `book/common/evaluation/wrapper-c.qmd`，生成章 `book/track-c/02-evaluation-system.qmd` 由 wrapper + body 同步。

## 2. 改动

- 公共核心 `book/common/evaluation/body.qmd`：
  - 不展开的后续章改为“不在本章展开”，删除“后续专门章节/后续校准章”悬空指代；
  - 补 `基准（Benchmark）` 独立定义；`MRR` / `NDCG@K` 补定义与类比；`Mock`、`bootstrap 区间`、`配对差值`、`可靠性图`、`ECE`（写明**绝对差**）、`Brier` 补定义或类比；
  - 复现性检查由五项改为七项（加模型卡/权重与运行环境，与 §1、自检、`repro_check.py` 一致）；训练 smoke test 描述改为“启动、loss 有限、日志完整、同 seed 复现”，去掉未实现的保存/加载；
  - judge 偏差与缓解改为回链基础册第 50 章 §50.4，本节只讲构造桩接法；
  - “指标落地”改为阈值/置信区间/成本；校准、可靠性图、ECE、Brier、Platt/Isotonic 只回链基础册第 29 章 L3，明确不计入概念簇与 C 册验收；
  - 表 `tbl-ev-4-landing` 删除“分数能否当概率”行，标题与引导改为阈值/区间/成本；
  - 全章“评测集”为统一术语；L3 补外部评测框架地图入口（lm-evaluation-harness、lighteval、HELM，标写作时入口、非推荐/非榜单）；bootstrap 在基础册第 25 章为 L3 的边界写明。
- wrapper `book/common/evaluation/wrapper-c.qmd`：
  - 前置加基础册第 25 章，并注明第 29 章校准为 L3 只回链；
  - 范围边界点名 C10 对齐实验、C12 推理性能、C8 大规模数据工程、B9 A/B 设计的内容；
  - 必做 2/3 去掉 `pass_all/overall`，并说明公共包不提供该汇总与生成评测检查器；
  - 必做 5 改用 `c02/judge_bias.py` 复现位置/长度两类偏差；
  - 必做 6 改用 `c02/contamination_check.py`（pass/fail/skip）；
  - 必做 7/8 统一在 `c02` 目录执行，退化候选路径改为 `../../common/evaluation/fixtures/fixture_candidate_degraded.json`；
  - 选做 2 改为改 `judge_stub` rubric/规则看一致率与门禁；L3 验收只收选做 3 或挑战 1–3，补外部框架与真实 judge 的前提/风险。
- 生成章 `book/track-c/02-evaluation-system.qmd`：按上述 wrapper + body 同步。
- c02 代码：
  - 新增 `judge_bias.py` + `fixtures/constructed_judge_pairs.json`（位置/长度偏差对照）；
  - 新增 `contamination_check.py` + `fixtures/constructed_eval_texts.json`、`constructed_train_clean.json`、`constructed_train_overlap.json`（pass/fail/skip，缺训练文本显式 skip 并写原因）；
  - `tests/test_c02.py` 新增 judge 偏差与污染检查的通过/失败/跳过/退出码用例；
  - `README.md` 修正“公共包含污染检查”的失实描述、退化候选路径、分工表（删除 `pass_all/overall` 在公共包的表述）、新增两个脚本的说明与退出码；
  - `RUNS.md` 更新为第 1 轮待复跑清单与正确路径；
  - `CHECKLIST.md` 补本轮检查项。
- 公共包文档/说明：`code/shiguang/common/evaluation/README.md` 声明不含 `pass_all/overall` 与污染检查命令、删“后续专门章节”；`calibration.py` 的 note 写“绝对差”。
- `GLOSSARY.md`：新增 训练 smoke test、成对偏好、构造桩、回归门禁、可靠性图、ECE。
- 未改 `pipeline/` 下任何文件；未改其他章、主站配置、`published.txt`。

## 3. 我跑了什么

- 本轮作者环境无命令执行权限（`python`/`pytest`/`ruff`/`build_track_common.py` 均被沙箱拒绝）；**未实跑**任何工程门。
- 调度方待跑命令见 `RUNS.md`：c02 的 smoke/gate/judge_bias/contamination_check/repro_check、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`；仓库根的 `build_track_common.py --check`、`check_track_common.py`、`check_merged_numbering.py`、`quarto render book/track-c`。

## 4. 我查了什么

- 对照 `code/shiguang/common/evaluation/main.py` 与 README 的命令表，确认公共包只有 `metrics/agreement/interval/calibration/gate/judge`，没有生成评测检查器、`pass_all/overall` 汇总或污染检查命令；`judge` CLI 默认 `judge_agreement` 不开启 `position_bias/length_bias`，`order_flip_count=0`。
- 对照 `smoke_and_regression.py` 的 `run_smoke`，`checks` 为 `data_contract/config/log/seed_repro/finite_loss`，无保存/加载。
- 对照 `repro_check.py` 的 `REQUIRED_TOP` 与内容规范 §2.12 复现清单：正文与 §1 按七项口径表述，代码 `REQUIRED_TOP` 为 8 个顶层字段（`code_version`/`data_version`/`model_card`/`hyperparams`/`seed`/`environment`/`command`/`result_record`），对应七项中的“关键超参与 seed”拆为 `hyperparams` + `seed`、运行环境为 `environment`。
- 对照基础册第 50 章 §50.4（judge 四类偏差与缓解）与第 29 章“阈值、校准与业务决策”（校准、可靠性图、Brier 为 L3），确认口径与边界。
- 对照基础册第 25 章（bootstrap 在 §25.6 L3）与本章前置清单。
- 对照 `docs/AI工程之路-全书方案-定稿.md` §3.5 方向 C 章清单，确认无“校准章”与后续 A/B、真实 judge 专门章，改为回链/不展开。
- grep 确认（第 3 轮复核）：生成章与公共核心无“评估集”混用、无“后续专门章节/后续校准章”、无“模型回归评测”、无“五项”“保存与加载”（`body.qmd:99`/生成章 `:138` 已删除）；`wrapper-c.qmd:35` 与生成章 `:35` §1 复现清单含“运行环境”。

## 5. 发现

- 上一版把基础册第 50 章的最小评测集检查器、`pass_all/overall` 误当作公共包能力写进验收；
- 公共包确实没有污染检查命令，C 侧最小演示缺失；
- c02 README/RUNS 中退化候选相对路径少一级，照抄必报 `input_error` 退出码 2；
- 复现清单在正文（五项）与代码（七项）之间不一致；
- 正文与代码对 smoke test 是否含保存/加载不一致；
- ECE 定义为“之差”而非“绝对差”；
- 多个术语未进 GLOSSARY，`NDCG@K`/`Brier`/`bootstrap`/`benchmark`/`Mock` 等缺定义或类比；
- 校准被提到 L2 却非本章概念簇，且第 29 章只是建议补读；
- 选做 1 标 L2 却被 L3 验收笼统覆盖；
- c02 文档与交付物失实（仍写“未实跑/占位共享段”，实际公共源已落盘）。

## 6. 结论

12 类问题已按主编意见逐条落实；第 6 轮双审双方通过，生成章 8298 字（≤8300），`stage=done`。调度方已实跑全部工程门与 `quarto render book/track-c`（见 `RUNS.md`）；仍未验证项与残余风险如实保留。

## 7. 残余风险

- 手工同步的生成章 `book/track-c/02-evaluation-system.qmd` 需由 `scripts/build_track_common.py` 重生成并 `--check` 0 diff 确认与 wrapper + body 逐字节一致；
- 新增的 `judge_bias.py`、`contamination_check.py`、测试用例未实跑，可能存在格式/逻辑小问题（如 `ruff format` 需自动整理）；
- 公共包 `code/shiguang/common/evaluation/` 的改动（README、`calibration.py` note）由公共源会话维护，需确认未被并行会话覆盖；
- 正文 body 改动涉及 B2 共享段，B2 生成章同步后需通读是否受“校准回链”“后续章”措辞影响；
- macOS/Linux/CI 与浏览器渲染未验证。
