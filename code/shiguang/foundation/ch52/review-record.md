# 第 16 章代码审查记录（review record）

## 1. 意图

为第 16 章提供离线、可复跑的测试时计算实验：48 道合成定价题、direct/CoT 构造模拟、自洽性投票、oracle/噪声验证器、token/成本算术。所有读数用于教学机制，不作为真实模型能力证据。

## 2. 改动

- 新增 `tasks.py`、`reasoner.py`、`voting.py`、`verifier.py`、`budget.py`、`main.py`。
- 新增 `configs/reason.json`、`configs/cost.example.json`。
- 新增 5 个测试文件、README/TESTTIME/DATA_CARD/RUNS/CHECKLIST。
- 纯标准库；不联网、不下载模型。

## 3. 我跑了什么

**本环境未运行任何命令。** 沙箱未放行 `python`/`pytest`/`ruff`/`compileall`；`RUNS.md` 记录调度方本机 2026-12-15 退出码 0，本环境未复现。第 5 节所列 lint 是审核方报告与本轮静态修复，**不是本环境 ruff 输出**；不把静态核对写成通过。

## 4. 我查了什么

- 逐行静态核对导入、函数签名、路径、seed 与公式。
- 题面公式与 `docs/case-shiguang.md` §6.20 对齐：去掉日期项、噪声与 clip；half-up；拒绝 x.5；答案 30–500。
- `RuleVerifier` 标 oracle/上界；`best-of-N = pass@N` 的条件写在 `verifier.py` 注释与正文。
- `NoisyVerifier` 参数是示例；`RUNS.md` 不写未跑读数。

## 5. 发现与修正（审核方报告/静态核对）

- 初稿 `main.py` 有一行无用的 `rule = RuleVerifier(...) if False else None`，已删除。
- `test_verifier.py` 初稿把 easy 题当 medium 用，已改为按 `difficulty` 取题。
- `DATA_CARD.md` 的难度判据写成四项结构特征；half-up 与 x.5 约束写进生成说明。
- 第 1 轮 lint：`tasks.py:29` 的 `Decimal("1")` 改为 `Decimal(1)`；`verifier.py:12` 与 `voting.py:8` 的 `typing.Sequence` 改为 `collections.abc.Sequence`；`voting.py:30/36` 同类 `Decimal("1")` 一并改为 `Decimal(1)`。工程门后由调度方 2026-12-15 退出码 0。
- 第 2 轮 lint：`voting.py:5-9` 的导入块按 isort 顺序重排（`collections.abc` 置于 `decimal` 前），修 I001；工程门后由调度方 2026-12-15 退出码 0。
- 第 3 轮：`voting.py` 的 `pass_at_k`/`maj_at_k`/`summarize` 先归一化；`majority_vote` 平票回退首条有效答案；`main.py` 加 `--difficulty`，`sc/verify/sweep` 输出含 difficulty，`sweep` 增 `direct/cot/sc/pass` 与 token 列，`verify` 每题派生噪声种子，成本单位改“元”；`tests/test_voting.py` 覆盖字符串答案与平票；新增 `requirements-plot.txt` 放 matplotlib，`requirements.txt` 只留 pytest/ruff。
- 第 4 轮：`voting.py` 保持归一化/平票实现；`main.py` 删除无效的 `budget --example`、删除未用 logger；`tasks.py` 的 `write_summary` 接收 seed；`TESTTIME.md` 写明 `verifier_seed+task_index`；表 16.4 按 `results/sc.csv` 回填；图 16.1 文案改为“5 个步骤”。
- 第 5 轮：`results/smoke/` 保存 smoke 产物；全量 `results/sc.csv`、`verify.csv`、`sweep.csv` 恢复并与表 16.4/16.5 对齐；RUNS 记录全量命令/seed/日期/退出码；`requirements-plot.txt` 锁定 `matplotlib==3.11.2`。

## 6. 结论

- 代码与数据口径按任务书与裁决落地；离线实验不依赖 GPU/API key。
- 静态核对通过；本环境运行与测试**未验证**；`RUNS.md` 记录调度方本机 2026-12-15 退出码 0（含 sc/verify/sweep/pytest/ruff），本环境未复现，不写成“本环境通过”。
- 表 16.4/16.5 采用 `results/*.csv` 的调度方复跑值；表 16.2 是解析期望，不由运行填充。

## 7. 残余风险

- `tasks.py` 的 while 循环依赖拒绝采样；若参数改动导致长期不满足 30–500，需要显式上限与报错（当前靠区间设计保证，未实跑验证）。
- `random.Random` 的序列在 Python 3.12 下可复现；跨版本不保证。
- `NoisyVerifier` 复用 oracle 打分再翻转，属于教学玩具，不能代表真实验证器。
- 48 题样本小，区间宽；正文不得用它排序真实模型。
