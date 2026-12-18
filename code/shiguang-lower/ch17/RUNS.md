# 第 17 章运行记录（RUNS）

> 状态：**工程门已由调度方实跑**（2026-12-15 首跑；2026-12-17 复核：`pytest` 18 passed、`ruff check` All checks passed、`ruff format --check` 24 files）。正文 demo/toy/表 17.4 的读数由调度方实跑回填；下列命令的退出码与其余读数待调度方复跑补全。未跑不写成“通过”，也不写成“数据门未通过”。

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| R17-01 | `python main.py data` | 1701/1702 | 文件已存在；退出码待补 | `data/summary.json`：400/100、60/20/20 族、240/80/80 条、360 正对 |
| R17-02 | `python main.py demo` | 1704 | 读数已回填；退出码待补 | 正文 §2 的 norms/cosine 为调度方实跑值；不再打印 vectors |
| R17-02b | `python main.py toy` | 1704 | 读数已回填；退出码待补 | 6 条文本/3 族/120 步；正文 §3 的 loss_before/after |
| R17-03 | `python main.py baseline` | 1704 | 读数已回填；退出码待补 | 表 17.4 三行；随机基线 MRR=0.1345 |
| R17-04 | `python main.py train --smoke` | 1703 | 未运行 | 2 epoch，写 `results/smoke/`；不用于正文表 17.4 |
| R17-05 | `python main.py train` | 1703 | 读数已回填；退出码待补 | 30 epoch，写 `results/model.pt` 与 `results/train_log.csv`；只到 val，不评估 test |
| R17-06 | `python main.py eval` | 1703 | 读数已回填；退出码待补 | 主模型 test 只在这里跑一次；表 17.4 的双塔行；旧 `errors.csv` 缺 correct 字段，待复跑覆盖 |
| R17-07 | `python main.py leak --epochs 10` | 1703 | 旧结果不可比；待复跑 | 旧 `leak.csv` 的 family/item 不同 test 池；新代码在同一 family test 池评估并报 all/seen |
| R17-08 | `python main.py all --smoke` | 1701–1704 | 未运行 | 本地冒烟；训练/评估/leak 写 `results/smoke/`；CI 不跑本命令 |
| R17-09 | `python -m pytest` | — | 未运行 | 单元测试 |
| R17-10 | `ruff check .` / `ruff format --check .` | — | 未运行 | 工程门 |
| R17-11 | `python -m compileall -q .` | — | 未运行 | 语法检查 |
| R17-12 | L3 预训练零样本对照 | — | 未运行/未验证 | 需 `requirements-l3.txt` 与联网；只作管线对照，不进 CI/验收 |

## 复跑注意

- 只跑离线部分；L1/L2 不下载模型、不联网。
- 全量与 smoke 分开；`results/smoke/` 的读数不能填正文表 17.4；smoke 的 leak 写 `results/smoke/leak.csv`。
- 表 17.4 已由 `results/baseline.csv`、`results/eval.json` 回填（2026-12-15）；其余未跑项标“未验证”。
- 旧 `results/leak.csv` 不可比（item 44/80 无同族正样本）；新 `leak.py` 在同一 family test 池评估，复跑后覆盖；见 `results/LEAK_NOTE.md`。
- test 仅 20 族/80 条；不报显著性、不写“效果更好”。
- L3 的 model ID/revision/实际 transformers 版本未验证；复跑时记录在 `CONTRAST.md` §6 与本表。
- 本机 CPU 运行时间/内存未记录；README 标“未验证”。
