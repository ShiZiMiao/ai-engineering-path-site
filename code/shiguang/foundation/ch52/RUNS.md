# 第 52 章运行记录（RUNS）

> 状态：**调度方本机已跑（2026-12-15，CPU，退出码 0）**；表 16.4 用 `results/sc.csv`（全量），表 16.5 用 `results/verify.csv`（hard）。
> `all --smoke` 现在自动写入 `results/smoke/`（N=1/4、全难度），不会覆盖全量；`results/smoke/` **不能**用于表 16.4/16.5。全量 `results/*.csv` 已从同次全量输出恢复，正文表可由工作区文件复核。表 16.2 是解析期望，不由运行填充。

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| R16-01 | `python main.py data` | 1601 | 已跑（本机 2026-12-15，退出码 0） | 生成 48 题与 `summary.json` |
| R16-02 | `python main.py cot` | 1602 | 已跑（本机 2026-12-15，退出码 0） | direct/CoT 模拟读数 |
| R16-03 | `python main.py sc --n 1,2,4,8,16` | 1602 | 已跑（本机 2026-12-15，退出码 0） | 全量结果在 `results/sc.csv` |
| R16-04 | `python main.py verify --n 8 --difficulty hard` | 1603+index | 已跑（本机 2026-12-15，退出码 0） | 全量结果在 `results/verify.csv` |
| R16-05 | `python main.py budget` | — | 已跑（本机 2026-12-15，退出码 0） | token/示例成本算术 |
| R16-06 | `python main.py sweep` | 1602 | 已跑（本机 2026-12-15，退出码 0） | 全量结果在 `results/sweep.csv` |
| R16-07 | `python main.py all --smoke` | 1601/1602/1603 | 已跑（本机 2026-12-15，退出码 0） | smoke 输出在 `results/smoke/`，不用于表 16.4/16.5 |
| R16-08 | `python -m pytest` | — | 已跑（本机 2026-12-15，退出码 0） | 单元测试 |
| R16-09 | `ruff check .` / `ruff format --check .` | — | 已跑（本机 2026-12-15，退出码 0） | 工程门 |
| R16-10 | `python -m compileall -q .` | — | 已跑（本机 2026-12-15，退出码 0） | 语法检查 |

## 复跑注意

- 只跑离线部分；不下载模型、不联网。
- `RuleVerifier` 是 oracle/上界；`NoisyVerifier` 是现实玩具，参数是示例。
- 48 题上的比例区间标“模拟抽样波动”，不外推到真实模型。
- L3 真实模型观察另记：沿用第 51 章 tag，只记输出/token/对错，不报准确率、不进 CI。
