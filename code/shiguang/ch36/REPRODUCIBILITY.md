# P1 复现清单

> 代码、数据、配置、模型、命令、结果六项可追溯；换一台机器按本页重跑。
> 数据是合成教学挂牌表，不是平台真实挂牌/成交；`risk_label` 是代理标签。

## 1. 六项清单

| 项 | 本次值 | 在哪核对 |
|---|---|---|
| 代码 commit | `not-a-git-repo` | `git rev-parse HEAD`；脏工作区带 `-dirty` |
| 数据指纹 | `9f9808fe1eeae7d7cb8a…` | `data.py`、`seed=2035` |
| 模型版本 | `t1-hist-v1`（artifact `6b52f5afa1c22ffa9446…`） | `HistGradientBoostingRegressor`，特征顺序见 meta |
| seed/config | `seed=2035`；固定超参见 `models.py` | 第 35 章表 35.3 |
| 复跑命令 | `train` → `freeze` → `test` → `report` → `repro` | `README.md` |
| 结果位置 | `REPORT.md`、`reports/test_run.json`、`runs.jsonl`、`EXPLAIN.md` | 本目录 |

## 2. 运行环境

- Python 3.12.10；Windows-11-10.0.26300-SP0
- numpy 2.5.5；pandas 3.1.2；scikit-learn 1.10.0；joblib 1.6.0
- 无 GPU、无 API key；安装依赖联网一次，运行不联网。

## 3. 数据与切分

- 原始表：5000 行 × 15 列；4,950 个唯一 `listing_id`，50 行重复在切分前去重；`seed=2035`。
- 切分：train/val/test = 3472/736/742（按 `listed_at` 日期边界）。
- test split 指纹：`06c376c1f138cb634600…`。
- 特征：T1 27 列；编码/插补只在 train 上 fit。

## 4. 冻结与 test

- 冻结时间：2026-12-12T17:29:08+00:00；模型：`t1-hist-v1`。
- T1 验收线：目标 MAE ≤ 22.0，最小可接受 ≤ 23.326。
- T2：no_model_launch；阈值 1.0959999999999999（val 定，test 不重算）。
- test 只评 T1 一次；重跑需 `--rerun "reason"`，追加到 `TEST_RUNS.md`。

## 5. 已知限制

- 合成教学挂牌表，不是平台真实挂牌/成交/规模
- T1 只用已成交行；T2 的 risk_label 是代理标签，不是欺诈真值
- 卖家历史是独立教学快照，不是 as-of 特征
- test 只评 T1 一次；T2 未开箱

## 6. 不能复现的部分

- 不同 scikit-learn/numpy 版本下，模型文件可能无法加载；先对齐版本，或按 `train` 重训。
- 浮点指标可能在小数末位不同；报告保留三位小数，差异不改变判定。
- 没有 Git 时 manifest 写 `not-a-git-repo`；L2 需要补 commit。
