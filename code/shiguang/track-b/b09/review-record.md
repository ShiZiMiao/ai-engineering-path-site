# B9 review record

- 日期：2026-12-25
- 范围：`book/track-b/09-ab-experiment-causal.qmd`；`book/track-b/assets/images/b09/fig-b9-1-experiment-pipeline-{light,dark}.svg`、`fig-b9-2-causal-methods-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b09/`（`data.py`、`stats.py`、`design.py`、`experiment.py`、`causal.py`、`uplift.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B9 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only；无 GPU、无 API key、无 Docker；不引入 pandas/scipy/statsmodels/DoWhy/EconML/CausalML/scikit-learn/PyTorch、实验平台 SDK、消息队列、数据库或外部服务
- 数据边界：`data.py` 运行时生成合成实验/观察性夹具，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不复用基础册第 25 章预演的字段、seed 与读数；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 9 章 B9《A/B 实验与因果》的最小可运行教学章：实验假设与设计单、分析单位、哈希/分层分流、SRM/AA、样本量与功效、主指标与护栏、新奇/首因、分层与辛普森、5 个决策状态、DID（含预趋势）、双模型 uplift，以及合成夹具、构造示例评估与测试。

## 我跑了什么 / 查出什么 / 改了什么

- **执行环境**：沙箱未授予 `python`/`pytest`/`ruff`/`quarto` 执行权限；**未实跑任何命令**。以下“检查项”来自静态读代码与逐条对照任务书/裁决，非运行结果；工程门待调度方实跑。
- **按辅助编辑四条裁决落实（初稿）**：
  1. `causal.py` 只实现 DID、预趋势检查与朴素比较；ITS 与倾向得分 IPW 只写在正文概念与 L3 选做，未放进代码主线；`check` 增加 `no_its_or_ipw_in_main`。
  2. `data.py` 使用 `GEN_SEED=9101`、`AA_SEED=9121` 与 `XU`/`XR`/`XO` 前缀；`REGISTERED_PREFIXES` 含案例圣经与第 25 章预演相关前缀（`R`/`U`/`E`/`X`/`RU`/`RD`/`RI`/`RE`/`RC` 等）；测试断言不与已登记前缀重叠、不复用第 25 章预演与 P5-B 字段。
  3. `experiment.py` 固定 `DECISION_STATES` 五个名称并按判定顺序排列（`invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`），`decision_state` 返回的 `order` 同序；`decision_state` 不输出 `ship`、不设 `ship_pending_guardrail`（与基础册第 25 章预演的 `ship`/`ship_pending_guardrail` 口径不同，正文 §3 已说明）；护栏字段 `negative_feedback` 标“合成教学字段”；`check` 断言 5 个状态固定且失配夹具判 `invalid_srm`、干净护栏判 `ship_pending_long_term`。
  4. 正文 §6 首次交代数据口径处只补一句独立夹具说明；首屏 callout 不写、章末不复述、不出现 §6.34/P5-B 内部编号。
- **静态核对**：
  - 正文正文粗算约 8,296 CJK（去章首、去代码块），未超 8,300；章首 callout 保持轻量折叠；
  - 图片固定 2 对深浅 SVG，正文 `assets/images/b09/...` 成对引用并带 `fig-alt`；Mermaid `{mermaid}` 放 §5；表格用 `@tbl-b9-*` 自动编号；
  - 正文未写方向名/裸章号/内部案例编号/“显然/易得/众所周知”/“模型回归评测”/`below_threshold`；正文只在说明与基础册第 25 章口径差异时提到 `ship_pending_guardrail` 与 `ship`（本章不输出这两个状态）；章首“本章怎么读”里的 `C-B9-1/2/3` 是任务书概念簇 ID（与 B8 的 `C-B8-*` 同口径），不是裸章号；
  - 代码导入关系：`main.py` 导入 `causal`/`data`/`design`/`experiment`/`metrics`/`stats`/`uplift`；`metrics.py` 以别名加载公共 `intervals.py`，加载时临时替换 `sys.modules["metrics"]` 并在 `finally` 恢复；未引入禁用依赖。

## 第 1 轮修改（主编审核 + 读者试读）

- **执行环境**：沙箱未授予执行权限，未实跑命令；本轮只做静态修改，工程门待调度方实跑。
- **按 8 条主编意见 + 3 条试读意见落实**：
  1. 决策状态口径：正文 §3 与表 2、§5 说明改为“`not_significant`、`significant_below_threshold`、`guardrail_regression` 与基础册第 25 章同名，`invalid_srm`、`ship_pending_long_term` 为本章新增；第 25 章护栏未模拟时用 `ship_pending_guardrail`、三层全过时用 `ship`；本章护栏已模拟、长期效应留下一章，故不设 `ship_pending_guardrail`、不输出 `ship`”；`experiment.py` 文档串与 `note`、README、REPORT、GLOSSARY 同步，GLOSSARY 表格行与术语边界行不再自相矛盾。
  2. `clean_units` 构造描述：正文 §6、README、REPORT 统一为处理组护栏事件率低于对照组（0.026 vs 0.030），不再写“与对照组相同”。
  3. `metrics.py` 分工：正文 §6 改为“`metrics.py` 只读加载公共评测包 `common_eval_intervals` 并只做 Wilson 区间薄封装（两比例检验、SRM、样本量/功效、DID、uplift 分位在 `stats.py`/`design.py`/`causal.py`/`uplift.py`，不在 `metrics.py` 重写）”，与 `metrics.py` 文档串、README 一致。
  4. REPORT `violation` 参数：改为 `pre2` 相对基线 +0.14（`OBS_PRETREND_SHIFT=0.14`）、`post` 相对基线 +0.12（`OBS_VIOLATION_POST=0.12`），`parallel` 的 post 为 +0.10（`OBS_EFFECT=0.10`），与 `data.py` 一致。
  5. 四类单位与相关术语：§4 补平均处理效应定义；§5 补异质效应定义、persuadables / sure things / lost causes / sleeping dogs 四类各自含义，自检参考思路同步；§4 补 ITS 水平/斜率、倾向得分重叠/正值性定义。
  6. 章末主流做法固定句：§8 L3 改为“本章写作时的主流做法是用 Python/NumPy 在合成夹具上搭最小实验设计、分流、SRM/AA、功效、因果与 uplift 对照，生产系统使用成熟的实验平台、功能开关/分流服务、统计与因果工具；工具与 API 2–3 年一变，请查最新文档。”
  7. L1/L2 层级一致：必做拆出 L1 第 4 条“跑通 `b09` 最小命令链（`python main.py check`）”，其余子命令读数归 L2 必做 5–6、工程门归 L2 必做 7；L1 验收与用时同步改为 `python main.py check`。
  8. 记录一致：正文验收里“B9 与基础册…、B1–B8”改为“本章与基础册…、前八章”；review record 的“未写”声明改为如实口径；CHECKLIST 同步。
  9. 试读意见：§5 四类单位、§3 决策状态与 §6 `clean_units` 描述、§4 ITS/倾向得分概念与自检参考思路同步补充解释。
- **残余风险 / 未验证**：
  - 未实跑：`check`/`power`/`aa`/`experiment`/`causal`/`uplift`、`pytest`、`ruff check`、`ruff format --check`、`compileall`、`scripts/count_cjk.py`、`quarto render` 与目检；
  - 合成夹具的统计性质（AA 假阳性率是否在 `0–0.15`、DID 平行场景估计偏差是否满足测试阈值、uplift 十分位观测增量方向、辛普森反转构造测试）为静态推理，待实跑确认；
  - `metrics.py` 动态加载公共 `intervals.py` 的模块恢复逻辑、`ruff` 格式与未用导入检查未实跑；
  - 发布配置/索引/CI 仍止于 B8，按任务书留待发布阶段；L3 真实平台/因果库地图未实机验证；
  - 沙箱环境遗留三个辅助脚本（未入 git，建议清理）。

## 第 2 轮修改（主编审核 + 读者试读）

- **执行环境**：沙箱未授予执行权限，未实跑命令；工程门待调度方实跑。
- **按 4 条试读/主编意见落实**：
  1. 辛普森演示落点：`causal.py` 新增 `naive_stratified`，`evaluate_causal` 每场景输出 `naive_strata`（按 `segment` 的 low/high 分层给出各组 `post` 均值与 `naive_diff`；观察性面板合并 `naive_diff < 0`、各层 `naive_diff > 0`、`reversal=true`）；`main.py` 的 `check` 新增 `causal_naive_strata_reversal`；正文 §3 第 84 行改为“用观察性面板 `causal` 的 `naive_strata` 与测试构造例演示”，§6 第 146 行补“`causal` 的 `naive_strata` 可看到合并与各层方向相反”，必做 5 改为先记录 `experiment` 的 `strata`/`segments`（随机化后 `reversal=false`），再运行 `causal` 记录 `naive_strata` 的 `reversal=true`；README/REPORT 同步说明 `experiment` 的 `strata`/`segments` 无反转、反转演示在 `causal` 与测试构造例。
  2. 平行趋势白话定义：正文 §4 第 111 行补“没有处理时两组应沿相同趋势变化”，并说明预趋势检查看干预前 `pre1 → pre2` 两组变化趋势是否接近。
  3. 倾向得分假设白话：正文 §4 第 113 行补“可观测混杂充分（影响处理和结局的混杂都在数据里观察到了）”“模型设定（算倾向得分的模型形式正确）”。
  4. `DECISION_STATES` 顺序：`experiment.py` 的 `DECISION_STATES` 改为判定顺序 `invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`，与 `decision_state` 的 `order` 一致；`tests/test_b09.py`、`experiment.py` 文档串、README、REPORT、CHECKLIST、GLOSSARY 同步。
- **残余风险 / 未验证**：未实跑（`check`/`power`/`aa`/`experiment`/`causal`/`uplift`、`pytest`、`ruff`、`compileall`、`scripts/count_cjk.py`、`quarto render` 与目检）；`naive_strata` 的方向与 `reversal=true` 为静态推理（观察性面板低基线层处理概率 0.8、高基线层 0.2，层内处理组 post 均 +0.10/+0.12，合并为负），待实跑确认。

## 结论

按任务书与四条裁决完成 B9 初稿，并按第 1、2 轮主编/试读意见修改；**未实跑命令**，工程门与读数待调度方实跑确认，不写成“已通过”。
