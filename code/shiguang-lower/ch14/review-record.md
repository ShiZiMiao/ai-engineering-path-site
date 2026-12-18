# 第 14 章代码审查记录

> 状态：**主编审核与读者试读通过；工程门待调度方实跑**。本环境未运行任何 Python/pytest/ruff 命令；“我跑了什么”如实写“没有跑”；表 14.3/14.8 为草案，表 14.7 为主编复算值（未验证，缺命令记录），全量读数待调度方复跑。
> 顶层审查记录：`review-record/chl14.md`。

## 1. 意图

用纯 Python + NumPy 在 CPU 上演示第 14 章的评测协议与可信度：

`evaldata.py`（240 条评测题/480 条构造输出/240 条偏好/40 双标）→ `checks.py`（四项检查与 overall）→ `judge.py`（stub judge 偏差）→ `contamination.py`（注入/检测/分数虚高）→ `metrics.py`（Wilson/配对/ kappa）→ `regression.py`（护栏否决）。

不下载模型、不调用 API、不联网；真实 judge/benchmark 只在 L3 可选。

## 2. 改动摘要

- 新增 `evaldata.py`、`systems.py`、`checks.py`、`metrics.py`、`judge.py`、`contamination.py`、`regression.py`、`main.py`。
- 新增 `configs/eval.json`、`requirements.txt`、`pyproject.toml`、`.env.example`、`.gitignore`。
- 新增 `tests/test_checks.py`、`test_metrics.py`、`test_judge.py`、`test_contamination.py`、`test_regression.py`、`test_data.py`。
- 新增 `README.md`、`DATA_CARD.md`、`EVAL.md`、`RUNS.md`、`CHECKLIST.md`、本记录。
- `docs/case-shiguang.md` §6.18 已登记（2026-12-15）；正文只引用读者可见的 `DATA_CARD.md`。

## 3. 我跑了什么

**没有跑任何 Python 命令。** 本写作环境未授权 Bash 执行 Python；以下命令未运行：

- `python main.py data`
- `python main.py eval`
- `python main.py judge`
- `python main.py contaminate`
- `python main.py ci`
- `python main.py regress`
- `python -m pytest`
- `ruff check .` / `ruff format --check .` / `python -m compileall -q .`

本记录不把静态核对写成运行通过。本环境未跑命令；表 14.7 的数值由主编复算，命令记录待补。

## 4. 我查了什么

- **计数**：240 items、4×60；480 outputs；240 preferences；40 double labels；2,000 docs；40 注入（30 exact + 10 near）。
- **字段**：items/outputs/preferences/double labels 的字段与数据卡一致；不设 `item_id`/`price`。
- **检查器**：四项口径与第 12 章中文名一致；`overall` 权重 0.2/0.4/0.2/0.2；`pass_all` 为严格诊断。
- **judge**：只读格式/长度/卖点数，不读事实；每次输出/表/图注要求标“构造示例”；位置偏差 15%。
- **污染**：精确子串 + 字符 5-gram 包含率 0.7（短文本教学值）；注入 30+10；检测结果含 exact/near/假阳性。
- **回归**：护栏 format/fact/length；主指标 coverage/overall；护栏任一 95% CI 上界 < 0 → rollback。
- **公式**：Wilson 中心/半宽；配对差值 `(c-b)/n` 与方差 `(b+c-(c-b)^2/n)/n^2`；kappa `(p_o-p_e)/(1-p_e)`；测试里有已知值对照。
- **安全/隐私**：无 API key、无真实 PII、不联网；`.env.example` 只在 L3 使用。
- **路径**：`main.py` 用 `Path(__file__).resolve().parent` 定位 `data/`、`results/`；从本章目录运行。
- **静态语法**：人工逐行核对括号、缩进、导入名、函数签名；未用编译器。

## 5. 发现与处理

| 发现 | 处理 |
|---|---|
| 任务书原写 5-gram 0.8；合成短文本插入空格后 5-gram 损失比例偏高 | 阈值改为 0.7（短文本教学值）；正文注明真实语料要按长度调阈值并审计假阳性 |
| v2 若只堆砌 1 个假卖点，stub judge 分数可能不高于 v1 | 描述/标题的 stuffed 加 2 个真卖点 + 1 个假卖点，保证 judge 偏好而事实检查失败；点任务仍只加 1 个假卖点 |
| 第 12 章的 format 只查前缀，length 查卖点条数 | 本章照此拆分，避免 format 与 length 重复扣分；卖点条数归 length |
| 任务书写 `systems.py` 生成 v1/v2；初版写在 `evaldata.py` | 已拆到 `systems.py`；`evaldata.build_outputs` 只做委托，保持数据/系统分层 |
| `overall` 若 fact 权重 0.4，v1 的 fact 100% 会让 v2 很难更高 | v1 设计 20% 缺格式 + 20% 覆盖不足，v2 设计 10% 堆砌 + 10% 超长；v2 的 overall 可以更高，同时 fact 更低，正好演示“总分掩盖护栏” |
| 可选 CI 图需要实测 CSV | 没有 `results/ci.csv` 就不生成；正文用表 14.8 的全样本率折算区间，标“草案” |

## 6. 残余风险

- 未跑 `main.py data`：240/480/240/40 与 exact/near 是设计值；实际以 `summary.json` 为准。
- 本环境未跑 `eval/judge/contaminate/ci/regress`；表 14.7 为主编复算值（命令记录待补），其余 rate/CI/kappa 未实测。
- 未跑 `pytest`：测试断言按固定 plan 计算；若失败，先看计数与方向，不调断言掩盖。
- 未跑 ruff/format/compileall：导入顺序、未使用变量、格式问题未验证。
- 未做 Mermaid/SVG 视觉检查；未在 macOS/Linux 实跑。
- `docs/case-shiguang.md` §6.18 已登记；正文引用读者可见的 `DATA_CARD.md`。许可证“教学示例 vs 待确认”口径仍待主编统一。

## 7. 待复跑清单

1. `python main.py data`：核对 `summary.json` 的 counts/by_task/seeds。
2. `python main.py eval`：核对 v1/v2 的 format/fact/length/coverage/overall/pass_all 方向。
3. `python main.py judge`：核对 agreement/kappa/flip_rate/human_kappa。
4. `python main.py contaminate`：核对注入/检出/假阳性/去污染前后。
5. `python main.py ci`：核对 n=30/60/120/240 的 Wilson 宽度与配对差值 CI。
6. `python main.py regress`：核对护栏 CI 与 rollback 结论。
7. `ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`pytest`、`python main.py all --smoke`。
8. Mermaid/SVG 视觉检查；CI workflow 实跑。

## 8. 第 1 轮修改（2026-12-15）

- `checks.py`：新增 `ALL_POINTS_SET`，`coverage_ok`/`coverage_count` 改用集合，修复 `set & tuple` 的 `TypeError`。
- `systems.py`：`v2_good`/`verbose` 的 tone 分支去掉输入里没有的 `p2`；改为 `V1_PLAN`/`V2_PLAN` + `output_seed` 旋转，seed 只换题不换计数；`memorizer` 显式接收 v1 输出。
- `evaldata.py`：`build_train_pool` 用 `contam_seed` 按 task 分层旋转选泄漏题；clean 子集通过率以实际 `contamination.csv` 为准，不假设等于全量。
- `contamination.py`：阈值 0.8→0.7（短文本教学值）；`score_compare` 用 v1 输出作为 clean 基线。
- `metrics.py`：新增 `wilson_ci_p`；`main.py ci` 改为按全样本率折算，不再使用抽样 seed。
- `judge.py`：`judge.csv` 增加 `len_v1`/`len_v2`/`format_v1`/`format_v2`；CLI 打印长度/格式分组比例。
- 表 14.3/14.8 填草案设计值；表 14.7 填主编复算值（未验证，缺命令记录）；表 14.5/14.9 填 6 条构造示例；全量读数待实跑。

## 9. 第 3 轮小修（2026-12-15）

- 正文 §4 偏差说明改为“位置/格式 stub 设计；长度描述性；自偏好只点名”，与表 14.6/图 14.2 一致。
- 表 14.7/EVAL 的额外命中原因改为“跨任务相同输入文本，需人工复核”。
- 评审结论：主编审核与读者试读通过；工程门仍待调度方实跑。
