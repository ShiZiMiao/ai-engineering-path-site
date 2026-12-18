# 第 14 章运行记录（RUNS）

> 记录复跑命令、seed、配置与读数位置。当前为起草版：命令未实跑；表 14.3/14.8 为草案，表 14.7 为主编复算值（命令记录待补），表 14.5/14.9 为 6 条构造示例；状态写“待复跑”，不写“通过”。

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| ch14-data | `python main.py data` | 2071/2072/2073/2074 | 待复跑 | 计数以 `data/summary.json` 为准 |
| ch14-eval | `python main.py eval` | 同上 | 待复跑 | 写 `results/eval.csv` |
| ch14-judge | `python main.py judge` | 同上 | 待复跑 | 构造示例；写 `results/judge.csv` |
| ch14-contaminate | `python main.py contaminate` | 2074 | 主编复算（未验证，缺命令记录） | 写 `results/contamination.csv` |
| ch14-ci | `python main.py ci` | 无额外 seed（按全样本率折算） | 待复跑 | 写 `results/ci.csv` |
| ch14-regress | `python main.py regress` | 同上 | 待复跑 | 写 `results/regression.csv` |
| ch14-smoke | `python main.py all --smoke` | 同上 | 待复跑 | CI 用；40 items / 200 docs |

## 复跑时要记录

- Python 版本、NumPy 版本、ruff 版本。
- `configs/eval.json` 的完整内容或 hash。
- `data/summary.json` 的计数与种子。
- 每个命令的退出码与最后 20 行输出。
- 未跑项与原因。

## 环境

- Python 3.12；Windows 优先。
- 不下载模型、不联网、不需要 API key。
- macOS/Linux 未验证。
