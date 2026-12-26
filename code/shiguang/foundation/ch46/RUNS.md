# 第 46 章实验记录（RUNS）

> 调度方已于 2026-12-23 在 Windows 11 / Python 3.12.10 / CPU 上实跑全部命令（exit 0）并回填；此前写作环境的“未验证草稿”状态已被下列实测替代。`results/*.csv` 已按本轮输出覆盖。

## 环境

| 项 | 值 |
|---|---|
| 日期 | 2026-12-23 |
| 机器/OS | Windows 11 家庭中文版 / Intel i7-13620H / 31.7 GiB RAM |
| Python | 3.12.10（项目 `.venv`） |
| CPU/线程 | CPU-only；默认线程 |
| 数据 seed | train/scaling=1010；mixture=1510；mixture vocab=1310；contamination=1710；heldout=1410 |
| 切分 seed | heldout val/test=1011 |
| 模型 init seed | scaling=1010（各尺寸同 seed）；mixture=1910；contamination=1810；train/smoke=1010 |

## 命令记录

| 命令 | 状态 | 读数 |
|---|---|---|
| `python main.py inspect` | 已跑 | example domain=keyboard；tokens 16；ids/inputs/targets 错位 1 位 |
| `python main.py train --steps 120` | 已跑 | params=109900 train_tokens=62194；step 120 train=2.6967 val=4.1442 ppl=63.07 |
| `python main.py scaling --sizes 32,48,64,96` | 已跑 | 见下表；slope=0.0816 intercept=0.5992 r2=0.8097 |
| `python main.py mixture` | 已跑 | 见下表；写 `results/mixture.csv` |
| `python main.py moe` | 已跑 | total=16900 active=4324 ratio=0.256；`gate_sum_per_token=1.0` |
| `python main.py contaminate --steps 160` | 已跑（L3） | 见下表；写 `results/contamination.csv` |
| `python main.py smoke` | 已跑 | `smoke PASS vocab=76 params=17708 val=4.3535 ppl=77.75` |
| `pytest` | 通过 | 20 passed, 12 skipped in 3.44s |
| `ruff check .` | 通过 | All checks passed |
| `ruff format --check .` | 通过 | 19 files already formatted |
| `python -m compileall -q .` | 通过 | exit 0 |

## scaling 读数

| `d_model` | 层数 | 参数量 | 训练 token 数 | val loss | val ppl | 耗时（s） |
|---|---|---|---|---|---|---|
| 32 | 2 | 30412 | 460800 | 4.248 | 70.00 | 13.41 |
| 48 | 2 | 64012 | 460800 | 4.593 | 98.83 | 20.01 |
| 64 | 2 | 109900 | 460800 | 4.467 | 87.07 | 14.73 |
| 96 | 2 | 238540 | 460800 | 5.120 | 167.40 | 20.97 |

拟合：`slope=+0.0816 intercept=0.5992 r2=0.8097`。**正斜率、未复现负趋势**；原因见正文/实验说明，不硬凑负斜率。

## mixture 读数

| 配比（键盘:耳机） | 键盘 val loss | 耳机 val loss | 备注 |
|---|---|---|---|
| 90:10 | 4.514 | 4.625 | 键盘权重最高，键盘 loss 不是最低 |
| 50:50 | 4.474 | 4.665 | 键盘 loss 最低；耳机居中 |
| 10:90 | 4.539 | 4.670 | 耳机权重最高，耳机 loss 反而最高 |

## contamination 读数（L3）

| 条件 | val loss | test loss | leaked docs | val token 3-gram 重叠 |
|---|---|---|---|---|
| clean | 4.212 | 4.217 | 0 | 0.0000 |
| leak | 3.959 | 3.963 | 80 | 0.9209 |

## 结论与残余风险

- 本机趋势：scaling 正斜率（误设定仅按当前口径记录）；mixture 与 contamination 读数如上。
- 不能外推的理由：tiny LM 合成语料/小步数，仅用于实验方法演示，不代表真实大规模预训练。
- 未验证：macOS 未验证（无 macOS 环境）；GPU 预训练、真实大规模语料不在本章范围。
