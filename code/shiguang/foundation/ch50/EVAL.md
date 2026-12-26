# 第 50 章评测记录（EVAL）

> 本文件记录评测协议与复跑结果。表 14.3/14.8 已由调度方本机实跑（2026-12-15）核对，读数与 `results/eval.csv` 一致；judge 与回归读数见 §3。

## 1. 评测协议（EV-v1）

- 评测集：`data/eval_items.csv`，240 条，`EV0001`–`EV0240`；4 类任务 × 60。
- 输出：`data/outputs.csv`，480 条构造输出（v1/v2），不是真实模型推理。
- 偏好：`data/preferences.csv`，240 条；双标 `data/double_labels.csv`，40 条。
- 检查器：`checks.py`；四项口径见正文表 14.2。
- `overall` 权重：format 0.2、fact 0.4、length 0.2、coverage 0.2。
- 主指标：coverage + overall；护栏：format + fact + length。
- 决策规则：护栏任一退化（差值 95% CI 上界 < 0）→ rollback；否则 overall 提升（CI 下界 > 0）且 coverage 不退化 → ship；否则 hold。
- 这是本章教学口径，不是平台规则或行业标准。

## 2. 命令

```powershell
python main.py data
python main.py eval
python main.py judge
python main.py contaminate
python main.py ci
python main.py regress
```

## 3. 结果（草案设计值/构造示例；复跑核对）

### 3.1 四项检查与 overall

| system | n | format | fact | length | coverage | overall | pass_all |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 | 240 | 80.0% | 100.0% | 100.0% | 85.0% | 0.930 | 65.0% |
| v2 | 240 | 100.0% | 90.0% | 92.5% | 100.0% | 0.945 | 82.5% |

> 本机实跑 `python main.py eval` 得到（2026-12-15，240 条），与 `results/eval.csv` 一致。

### 3.2 stub judge（构造示例，不是真实模型输出）

| 指标 | 值 |
|---|---|
| judge-human agreement | 83.3%（6 条构造示例） |
| judge-human kappa | 0.714（6 条构造示例） |
| A/B 顺序翻转率 | 16.7%（6 条构造示例） |
| human-human agreement（6 条构造示例） | 83.3% |
| human-human kappa | 0.714 |

> 全量 240 条的 agreement/kappa 与长度/格式分组比例，以 `python main.py judge` 输出和 `results/judge.csv` 为准。

### 3.3 污染

| 项 | 值 |
|---|---|
| 注入条数 | 40（30 exact + 10 near） |
| 检出条数 | 44（exact 31 + near 13） |
| 额外命中 | 4（1 exact + 3 near；跨任务相同输入文本，需人工复核） |
| memorizer 全部 pass_all | 74.2% |
| 干净子集 pass_all | 68.4% |
| 泄漏子集 pass_all | 100.0% |

> 主编复算值（未验证，缺命令/输出记录）；检出命中全部按泄漏计入，额外 4 条待复核；以 `results/contamination.csv` 为准。

### 3.4 样本量与配对差值

| n | v1 pass_all [95% CI] | v2 pass_all [95% CI] |
|---:|---|---|
| 30 | 65.0% [47.1, 79.5] | 82.5% [65.5, 92.1] |
| 60 | 65.0% [52.4, 75.8] | 82.5% [71.0, 90.1] |
| 120 | 65.0% [56.1, 72.9] | 82.5% [74.7, 88.3] |
| 240 | 65.0% [58.8, 70.8] | 82.5% [77.2, 86.8] |

> 按全样本率折算的 Wilson 区间；复跑以 `results/ci.csv` 为准。
> 配对差值（v2−v1）描述性为 +17.5pp；配对 CI 以 `results/ci.csv` 为准。

## 4. 失败类型（复跑后补）

- fact：堆砌输入里没有的卖点。
- length：标题/描述/改写超长。
- coverage：标题/描述缺卖点；卖点不足 2 条。
- format：缺固定前缀。
- judge 与人工分歧：judge 偏好更长/更格式化但事实错误的 v2。

## 5. 结论与限制

- 本章不证明“v2 更强”；只演示如何用协议、检查器、judge、CI 与护栏做版本比较。
- 所有数据是合成教学数据；所有 judge 结果是构造示例；不用于对外跑分或选型。
- 未跑项：`python main.py ...`、ruff/format/compileall/pytest、Mermaid/SVG 视觉检查、macOS/Linux；3.1/3.4 为草案设计值，3.3 为主编复算值（命令记录待补），3.2 为 6 条构造示例；全量读数以复跑 CSV 为准。
