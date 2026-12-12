# 第 35 章实验记录（模板 + 本次运行）

> 原则：先写读数口径，再跑；同一张表只改一个变量；test 不参与。
> 本章不引入实验追踪工具，只保留可复跑的文本记录；第 36 章把它并进复现清单。
> 下表为主编本机复跑（sklearn 1.10.0）的记录；护栏/延迟的逐行值由 `python main.py compare` 输出。

## 1. 固定口径

- 数据：`data.py`，`seed=2035`；train/val/test 按 `listed_at` 日期边界切分；
- T1：train 只用已成交行；主指标 MAE，护栏 RMSE/P95，延迟口径单条、CPU、特征已就绪；
- T2：train 用全部行；主指标 Recall@前 5% 容量，护栏误报数/精确率/AP；
- 选型规则：先在 val 上比主指标，再看护栏/延迟/简单性；不按 test 选；
- 模型版本固定：`t1-<family>-v1`、`t2-<family>-v1`；
- 任何编码/插补只在 train 上 fit。

## 2. 运行记录

| run_id | task | model | features | seed | primary | guardrails | p95_ms | command | 结论 |
|---|---|---|---|---|---|---|---|---|---|
| t1-baseline | T1 | 分层中位数 | 品类/型号/成色 | 2035 | MAE 25.918 | RMSE 37.746 / P95 绝对误差 86.325 | 0.0064（示例） | `python main.py compare` | 冻结基线 |
| t1-linear-v1 | T1 | 线性回归 | 27 列 | 2035 | MAE 26.955 | RMSE 36.220 / P95 绝对误差 75.644 | 见 `compare` 输出 | `python main.py compare` | 未过线 |
| t1-forest-v1 | T1 | 随机森林 | 27 列 | 2035 | MAE 20.605 | 见 `compare` 输出 | 见 `compare` 输出 | `python main.py compare` | 过 MAE 线 |
| t1-hist-v1 | T1 | HistGBM | 27 列 | 2035 | MAE 20.118 | RMSE 30.037 / P95 绝对误差 64.948 | 5.817 | `python main.py compare` | 过 MAE 线；选型 |
| t2-baseline | T2 | 透明风险分 | 低价/卖家/缺失/冲突 | 2035 | Recall 0.258 | 精确率 0.216 / FP 29 / AP 0.206 | 见 `compare` 输出 | `python main.py compare` | 冻结基线 |
| t2-logistic-v1 | T2 | 逻辑回归 | 39 列 | 2035 | Recall 0.226 | 见 `compare` 输出 | 见 `compare` 输出 | `python main.py compare` | 未过线 |
| t2-forest-v1 | T2 | 随机森林 | 39 列 | 2035 | Recall 0.129 | 见 `compare` 输出 | 见 `compare` 输出 | `python main.py compare` | 未过线 |
| t2-hist-v1 | T2 | HistGBM | 39 列 | 2035 | Recall 0.065 | 见 `compare` 输出 | 见 `compare` 输出 | `python main.py compare` | 未过线 |

## 3. 消融记录

| task | 诊断对象 | 去掉的组 | 主指标 | 相对 full 的变化 | 结论 |
|---|---|---|---|---|---|
| T1 | HistGBM | 型号 one-hot | MAE 20.118 → 49.255 | +29.137 | 型号是主信号 |
| T1 | HistGBM | 缺失指示 | MAE 20.118 → 20.282 | +0.164 | 接近噪声 |
| T1 | HistGBM | 使用月数 + 配件 | MAE 20.118 → 20.726 | +0.608 | 有贡献但不大 |
| T1 | HistGBM | 成色 | MAE 20.118 → 21.813 | +1.695 | 成色是价格信号 |
| T2 | 逻辑回归 | 价差组 | Recall 0.226 → 0.226 | 0.000 | 无变化 |
| T2 | 逻辑回归 | 卖家组 | Recall 0.226 → 0.226 | 0.000 | 无变化 |
| T2 | 逻辑回归 | 标题组 | Recall 0.226 → 0.097 | -0.129 | 标题组有贡献 |
| T2 | 逻辑回归 | 型号 one-hot | Recall 0.226 → 0.226 | 0.000 | 无变化 |

## 4. 运行环境

- Python 3.12.10；numpy 2.5.5、pandas 3.1.2、scikit-learn 1.10.0、matplotlib 3.11.2；
- pytest 9.2.0；ruff 0.17.1（全局，不在 venv 内）；
- 运行命令：`python main.py compare` / `ablation` / `errors`；
- 结果位置：本文件 + `ERROR_ANALYSIS.md`；图 35.2 在 `book/assets/images/ch35/`。
