# A12 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“待调度方实跑”；离线检查不是平台真实读数、模型评测或真实 judge 结果。

## 1. 意图

在 A11 数据卡与数据测试之后，用离线 CPU-only 的教学代码接上“评测协议自检”：只核对评测协议的必填字段与禁用/混用术语，配合公共 `code/shiguang/common/evaluation/` 做指标、区间、一致性、校准与回归门禁演示；不重复实现公共包，不调用真实模型。

## 2. 改动摘要

- 新增 `book/common/evaluation/wrapper-a.qmd`：YAML `crossref`、H1 `# 评测体系`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（A2 RAG + A3 Agent 候选改动、A11 数据卡之后的一天；只场景点名 Mock、固定样例、轨迹评测、非确定性输出）、固定收束句、共享标记与章末（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 / 用时 / 下一章问题）。零新增图。
- 生成章 `book/track-a/12-evaluation-system.qmd`：按 `build_track_common.py` 的拼装规则由 wrapper-a + 公共 `body.qmd` 生成；共享段与 `body.qmd` 一致。
- 新增 `code/shiguang/track-a/a12/`：`protocol_check.py`（只核对协议字段与术语，不是指标、不是模型能力门禁；禁用 `模型回归评测` 与混用短语 `回归任务评测`/`软件回归评测`，不禁合法术语“回归任务（regression task）”）、`practice.py`（4 个 TODO）、`fixtures/`（完整/缺失协议与配对通过标记，均标构造示例）、`tests/test_a12.py`（含 `test_legit_regression_task_passes`、`test_mixed_phrase_regression_task_eval_is_flagged`）、`tests/test_practice.py`、`EVAL_PROTOCOL.md`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 预览挂载：`book/track-a/_quarto.yml` 的 `chapters` 加入 `12-evaluation-system.qmd`；`.github/workflows/track-a.yml` 依赖安装行与 `for d in ... a12` 离线循环；不动 `_quarto-publish.yml`、`index.qmd`、主 `book/_quarto.yml`、`published.txt`，不发布。
- **跨公共源改动（待主编裁决）**：第二轮审稿意见要求修改共享 `body.qmd` 的表述（评测/离线评估类比、IR 指标口径、评测集版本、校准与一致性口径、五类检查类比、kappa 措辞、镜像题/n-gram、契约字段与 `FX`/`QX`/`FXR`、`ruff format --check` 命令、L3 未验证说明等），已修改 `book/common/evaluation/body.qmd`，并同步 `book/track-b/02-evaluation-system.qmd`、`book/track-c/02-evaluation-system.qmd` 共享段与 `book/track-a/12-evaluation-system.qmd` 共享段。该跨公共源改动待主编确认；若不批准，需回退共享 `body.qmd`、B2/C2 与 A12 共享段，仅在 wrapper 内处理。

## 3. 我跑了什么

- 作者环境**未执行命令**：`protocol_check.py`、`pytest`、`ruff check .`、`ruff format --check .`、`compileall`、`build_track_common.py --check`、`check_merged_numbering.py`、`quarto render`、`count_cjk.py` 均未运行，待调度方实跑；`RUNS.md` 未预填新读数。
- 调度方提供的实测数（前次/本轮实测）：全章 A12 8,295 CJK、wrapper 正文 2,033、共享 `body.qmd` 6,262、B2 8,290、C2 8,291、`build_track_common.py --check` 输出 `ok: 12 shared chapter(s) up to date`。
- 静态核对：wrapper 共享标记恰好一对、中间只有空行；wrapper 无内部案例编号/方向名/裸章号/手写图表号/别册方向内 ID；`grep` 无“A/B 设计见 A10”、无 B9/方向名。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 协议自检职责 | `protocol_check.py` 只做两件事：核对必填字段（`eval_set_version`、`split`、`seed`、`main_metric`、`guardrail_metrics`、`slice_sample_sizes`、`interval`、`cost_latency`、`rerun_command`）与检查禁用/混用术语；不计算指标、不替代公共 `gate`；`seed=0` 视为合法显式配置 |
| 退出码 | 0 通过（不含指标结论）、1 字段缺失/禁用术语、2 文件缺失/非法 JSON/非对象 |
| 夹具声明 | 三个夹具在 `_note`、`fixtures/README.md`、`README.md`、`EVAL_PROTOCOL.md` 标注“构造示例/测试夹具，不是数据集”；不复用 A1/A2/A3 读数；不新增 seed/契约/ID 体系 |
| 配对夹具 | `constructed_pair_checks.csv` 12 行 `row,sys_v1,sys_v2`，读取公共 `contract.json` 的 `paired_cols` 与 `bootstrap_seed=20261223` |
| 不复制 b02/c02 | 未复制 `report_check.py`/`smoke_and_regression.py`/`repro_check.py`/`contamination_check.py`/`judge_bias.py`；训练 smoke test、复现核对、污染检查、judge 偏差不进 A12 验收 |
| 数据口径 | 不重跑 A2 test、不改 A1–A11 与公共代码/夹具；不改 `docs/case-shiguang.md`；未新增数据事实/ID/schema/seed/切分/gold |
| 术语 | 统一“模型能力回归评测/退化评测”；`测试集 ≠ 评测集`；A/B 只作引子 + 基本逻辑回链基础册第 25 章 + 灰度与反馈闭环回链 A18 + 实验设计不在 A 册展开；A10 只在成本/延迟语境；A3 Mock 场景轨迹归类为软件测试 |

## 5. 发现与残余风险

- 作者环境未执行命令，残余风险：`ruff format` 可能微调换行；`pytest` 断言与实际输出（如缺失字段列表）需实跑确认；`count_cjk.py` 实测值若超 8,300 需再压 wrapper（不改 `body.qmd`）。
- 跨公共源改动（`body.qmd` 与 B2/C2 共享段）待主编确认；若不批准，需要回退并只在 wrapper 处理，涉及多项审稿意见的落地方式会随之改变。
- 两条公共源已知项（公共 README 表述早于 A 册接入、公共 RUNS 21 条复跑记录待更新）：不改公共源，记在 a12 `RUNS.md` 与 `CHECKLIST.md`。
- 真实 LLM-as-judge、外部评测集、真实模型/API/GPU：只给地图，未运行、未验证。

## 6. 结论

改动口径已在 wrapper、生成章、a12 代码、夹具、测试与文档中对齐；调度方前次实测字数与组装检查在案；作者环境未执行命令，工程门与 render 待调度方实跑并按实际回填 `RUNS.md`；在实跑通过前，不宣称“已通过工程门”。
