# 第 53 章运行记录（RUNS）

> 状态：**工程门与全部离线命令已由调度方实跑**（2026-12-23 复跑：`pytest` 18 passed、`ruff check` All checks passed、`ruff format --check` 24 files、`compileall` 通过；`main.py all --smoke` exit 0，并顺带修复 `cmd_baseline` 写 `baseline.csv` 时多出两个 metrics 键导致 `DictWriter` 报错的 bug）。正文 demo/toy/表 17.4 的读数由调度方实跑回填。

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| R17-01 | `python main.py data` | 1701/1702 | 已跑（exit 0） | `data/summary.json`：400/100、60/20/20 族、240/80/80 条、360 正对 |
| R17-02 | `python main.py demo` | 1704 | 已跑（exit 0） | 正文 §2 的 norms/cosine 为调度方实跑值；不再打印 vectors |
| R17-02b | `python main.py toy` | 1704 | 已跑（exit 0） | 6 条文本/3 族/120 步；正文 §3 的 loss_before/after |
| R17-03 | `python main.py baseline` | 1704 | 已跑（exit 0） | 表 17.4 三行；随机基线 MRR=0.1345；修复写 CSV 时携带多余 metrics 键的 bug |
| R17-04 | `python main.py train --smoke` | 1703 | 已跑 | 2 epoch；val_recall@1=0.2500、val_recall@5=0.6125；写 `results/smoke/` |
| R17-05 | `python main.py train` | 1703 | 读数已回填；退出码 0 | 30 epoch，写 `results/model.pt` 与 `results/train_log.csv`；只到 val，不评估 test |
| R17-06 | `python main.py eval` | 1703 | 已跑（exit 0） | 主模型 test：recall@1=0.2250、recall@5=0.6625、MRR=0.3921；errors=62 写入 `results/errors.csv` |
| R17-07 | `python main.py leak --epochs 10` | 1703 | 已复跑（exit 0） | family all 0.2250/0.6625/0.3921（R1/R5/MRR）；family seen 0.2237/0.6579/0.3873；item all 0.2875/0.7000/0.4698；item seen 0.2895/0.6842/0.4704；test_queries=80 seen=76 |
| R17-08 | `python main.py all --smoke` | 1701–1704 | 已跑（exit 0，修复 baseline CSV bug 后） | 写 `results/smoke/`；CI 不跑本命令 |
| R17-09 | `python -m pytest` | — | 通过 | 18 passed in 4.23s |
| R17-10 | `ruff check .` / `ruff format --check .` | — | 通过 | All checks passed；24 files already formatted |
| R17-11 | `python -m compileall -q .` | — | 通过 | exit 0 |
| R17-12 | L3 预训练零样本对照 | — | 不适用（仓库无实现） | `README`/`CONTRAST.md` 只列依赖与协议说明，未包含可执行的预训练对照脚本；属读者扩展/方向册范围，本轮不写数字 |

## 复跑注意

- 只跑离线部分；L1/L2 不下载模型、不联网。
- 全量与 smoke 分开；`results/smoke/` 的读数不能填正文表 17.4；smoke 的 leak 写 `results/smoke/leak.csv`。
- 表 17.4 已由 `results/baseline.csv`、`results/eval.json` 回填（2026-12-15）；其余未跑项标“未验证”。
- 旧 `results/leak.csv` 不可比（item 44/80 无同族正样本）；新 `leak.py` 在同一 family test 池评估，复跑后覆盖；见 `results/LEAK_NOTE.md`。
- test 仅 20 族/80 条；不报显著性、不写“效果更好”。
- L3 的 model ID/revision/实际 transformers 版本未验证；复跑时记录在 `CONTRAST.md` §6 与本表。
- 本机 CPU 运行时间/内存未记录；README 标“未验证”。
