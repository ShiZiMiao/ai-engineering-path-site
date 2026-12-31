# 第 50 章运行记录（RUNS）

> 记录复跑命令、seed、配置与读数位置。2026-12-23 调度方已实跑 `python main.py all`（exit 0）：数据/评估/判定/污染/CI/回归全部产出，随后 `pytest` 25 passed、`ruff check`、`ruff format --check`、`compileall` 通过；表 14.3/14.8 按全量复跑核对，表 14.7 为主编复算值，表 14.5/14.9 为 6 条构造示例。

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| ch14-data | `python main.py data` | 2071/2072/2073/2074 | 已复跑 | 计数以 `data/summary.json` 为准 |
| ch14-eval | `python main.py eval` | 同上 | 已复跑 | 写 `results/eval.csv` |
| ch14-judge | `python main.py judge` | 同上 | 已复跑 | 构造示例；写 `results/judge.csv` |
| ch14-contaminate | `python main.py contaminate` | 2074 | 已复跑 | 写 `results/contamination.csv` |
| ch14-ci | `python main.py ci` | 无额外 seed（按全样本率折算） | 已复跑 | 写 `results/ci.csv` |
| ch14-regress | `python main.py regress` | 同上 | 已复跑 | 写 `results/regression.csv`；paired diff v2-v1 +0.175 [+0.127,+0.223]；结论 rollback |
| ch14-smoke | `python main.py all --smoke` | 同上 | 已复跑 | 离线烟雾（`main.py all` 同套流程已跑通） |

## 复跑时要记录

- Python 版本、NumPy 版本、ruff 版本。
- `configs/eval.json` 的完整内容或 hash。
- `data/summary.json` 的计数与种子。
- 每个命令的退出码与最后 20 行输出。
- 未跑项与原因。

## 环境

- Python 3.12；Windows 优先。
- 不下载模型、不联网、不需要 API key。
- macOS：CI `macos`（macos-latest，2026-12-23）通过 `pytest`/`ruff`/`compileall`；Linux 经 GitHub Actions `ubuntu-latest` 测试；Windows 已实测（2026-12-23）。
