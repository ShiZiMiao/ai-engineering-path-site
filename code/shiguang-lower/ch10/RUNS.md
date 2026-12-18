# 第 10 章实验记录（RUNS）

> 本文件是实验记录模板，不是已跑结果。每次运行填一行/一节；未跑项写
> “未验证”，不要补数字。命令都在 `code/shiguang-lower/ch10/` 下执行。
>
> **数据来源（重要）**：scaling/mixture/contamination 的数值来自一次试读反馈运行；
> 写作环境未执行 Python，环境/日期/commit 未记录，仅作未验证草稿。`results/*.csv`
> 已按同一套读数回填；`scaling.csv` 标 `feedback_params_not_a_run`，`params` 按当前
> config 填，`val_ppl`/`elapsed_s` 为 `NA`，不是完整运行结果，待本机重跑覆盖。

## 环境

| 项 | 值 |
|---|---|
| 日期 | 待填 |
| 机器/OS | 待填 |
| Python | `py -3.12 --version` 待填 |
| torch | 待填（`python -c "import torch; print(torch.__version__)"`） |
| CPU/线程 | 待填 |
| 代码 commit | 待填 |
| 数据 seed | train/scaling=1010；mixture=1510；mixture vocab=1310；contamination=1710；heldout=1410 |
| 切分 seed | heldout val/test=1011 |
| 模型 init seed | scaling=1010（各尺寸同 seed）；mixture=1910；contamination=1810；train/smoke=1010 |

## 命令记录

| 命令 | 状态 | 备注 |
|---|---|---|
| `python main.py inspect` | 未验证 | 记录 docs/tokens/vocab/params |
| `python main.py train --steps 120` | 未验证 | 记录 train/val/ppl/耗时 |
| `python main.py scaling --sizes 32,48,64,96` | 未验证 | 记录 `results/scaling.csv`、slope/intercept/r2 |
| `python main.py mixture` | 未验证 | 记录 `results/mixture.csv`、per-domain loss |
| `python main.py moe` | 未验证 | 记录 total/active/routing_counts |
| `python main.py contaminate --steps 160` | 未验证（L3） | 记录 clean/leak val/test 与 `val_token_3gram_overlap` |
| `python main.py smoke` | 未验证 | 记录 PASS 与 loss |
| `pytest` | 未验证 | 记录 passed/skipped/failed |
| `ruff check .` | 未验证 | 记录退出码 |
| `ruff format --check .` | 未验证 | 记录退出码 |
| `python -m compileall -q .` | 未验证 | 记录退出码 |

## scaling 读数

| `d_model` | 层数 | 参数量 | 训练 token 数 | val loss | val ppl | 耗时 |
|---|---|---|---|---|---|---|
| 32 | 2 | 30412 | 460800 | 4.243 | 待填 | 待填 |
| 48 | 2 | 64012 | 460800 | 4.596 | 待填 | 待填 |
| 64 | 2 | 109900 | 460800 | 4.462 | 待填 | 待填 |
| 96 | 2 | 238540 | 460800 | 5.128 | 待填 | 待填 |

拟合：`slope=+0.0827 intercept=待填 r2=0.805`（用上面这组 N/L 复算）。参数量按当前
config 计算（V=76、2 层、d_ff=4d）；val loss 为试读反馈读数（未验证）。**正斜率、未复现负趋势**；
写清原因，不硬凑负斜率。

## mixture 读数

| 配比（键盘:耳机） | 键盘 val loss | 耳机 val loss | 备注 |
|---|---|---|---|
| 90:10 | 4.514 | 4.614 | 键盘权重最高，键盘 loss 不是最低 |
| 50:50 | 4.468 | 4.652 | 键盘 loss 最低；耳机居中 |
| 10:90 | 4.549 | 4.666 | 耳机权重最高，耳机 loss 反而最高 |

## contamination 读数（L3）

| 条件 | val loss | test loss | leaked docs | val token 3-gram 重叠 |
|---|---|---|---|---|
| clean | 4.204 | 4.208 | 0 | 0.0000 |
| leak | 3.985 | 3.989 | 80 | 0.9209 |

## 结论与残余风险

- 本机趋势：待填。
- 不能外推的理由：待填。
- 未验证项：待填（至少写 pytest/ruff/compileall/quarto/CI）。
