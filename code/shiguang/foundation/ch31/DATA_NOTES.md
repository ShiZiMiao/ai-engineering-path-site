# 第 31 章数据说明（DATA_NOTES）

> 本文件写数据口径与主编复跑读数；未验证项与 test 使用次数见 `review-record.md`。
> 读数环境为 3.13.15 / NumPy 2.5.3；本章按 3.12 / 2.5.5 写，复跑允许末位差异。

## 来源与口径

- 复用案例圣经 §6.10 的 360 行同型号键盘合成样本；生成器与 `seed=2029` 与
  `code/shiguang/foundation/ch30/data.py` 一致，不另造数据。
- 原始 9 字段：`listing_id`、`listed_price`、`sold_price`、`condition`、
  `usage_months`、`switch_type`、`has_box`、`title`、`listed_at`。
- 派生标签：`is_deep_discount = sold_price / listed_price < 0.80`；不写回原始 9 字段。
- 特征：9 列（`listed_price`、`usage_months`、`has_box`、成色 2 列、轴体 3 列、
  `months_since_start`）；树模型不做缩放。
- 切分：按 `listed_at` 排序后 60/20/20；train=216、val=72、test=72。
- 生成式没有特征交互项；成交价有 `clip(30, 500)` 截断和取整。`clip_hits` 由
  `python main.py split` 统计，等于边界不算截断。
- 二维 XOR 数据只用于图 31.1 的“分段边界”示意，`seed=31`，不进指标/数据卡。
- 本教学样本不用于 P1 真实定价；不复现 260/280。

## 已核对的数据事实（来自第 29/30 章登记与静态核对）

- rows：360
- unique_ids：360
- id_range：`E0001 .. E0360`
- date_range：`2024-01-01 .. 2025-06-30`
- positive：100（27.8%）
- train/val/test：216/72/72
- 第 30 章线性回归验证集读数：MAE 10.323、RMSE 12.449、R² 0.974；
  规则基线 0.85×挂牌价：MAE 15.526、RMSE 19.930、R² 0.933。
- 第 30 章从零逻辑回归（等价 `C=1e6`）验证集：Accuracy 0.750、P 0.545、
  R 0.600、F1 0.571、AUC 0.838。

## 主编复跑读数（2026-12-12，3.13.15 / NumPy 2.5.3）

- `python main.py split`：360 行、100 正例（27.8%）、216/72/72；`clip_hits: 0`。
- `python main.py demo_split`：Gini 0.500→0.000；方差 2191.667→166.667；
  阈值 10.5。
- `python main.py tree`：depth=3、8 叶、15 节点；val MAE 16.640、RMSE 21.796、
  R² 0.920；8 个叶全部按 `listed_price` 切。
- `python main.py tree_cls`：F1 0.516、AUC 0.735。
- `python main.py depth`：val MAE 38.06、23.14、16.64、17.99、17.02、17.19；
  最低 depth=3，不是干净 U 形。
- `python main.py leaf`：best leaf=1、val MAE 15.445；leaf=32 时 23.630。
- `python main.py forest`：val MAE 13.116。
- `python main.py boosting`：val MAE 11.927；本机需 `OMP_NUM_THREADS=1` 绕过
  Windows 命名管道限制，这是环境限制，不是数据差异。
- `python main.py compare`：线性 10.323 最低；单树 16.640、森林 13.116、
  GBDT 11.927。
- `python main.py importance`：`listed_price` 0.913/72.014；`usage_months`
  0.049/2.402；`months_since_start` 0.021/0.000。
- `python main.py cart`：与 sklearn 预测一致。
- `pytest`：主编复跑 12 通过、10 skip；本轮新增分类/调参测试未复跑。
- `python main.py check`：`check: ok`；`shap: skipped`。
- `python main.py report`：只读环境拒绝写 `exports/`，未生成 test 表。
- `shap` / `lightgbm`：未安装；`boosting_lgbm` 打印 `skipped`。
- 图 31.1/31.2/31.3：当前 SVG 为示意/手绘；`make_figures.py` 未运行。

## 版本与复跑

- 本章按 Python 3.12 写与验收；`requires-python = ">=3.12,<3.13"`。
- base 依赖与第 29 章对齐：NumPy 2.5.5、pandas 2.3.3、scikit-learn 1.9.1、
  SciPy 1.18.1；L2 可选依赖锁 `lightgbm==4.5.0`、`shap==0.46.0`，
  安装后需做 import smoke test。
- 第 30 章按 Python 3.13.15 试读复跑；其 review record 写“不再保留 3.12 主路径”。
  本章按裁决采用 3.12，不回改第 30 章；第 30 章 3.13.15 与 CI 3.12 的差异
  列为全书待统一项。

## test 使用次数

- 第 29 章已把同一 test 用于规则基线的最终报告。
- 第 30 章只把 test 用于最终模型一次。
- 第 31 章第三次使用同一 test，仅作教学对照，不是独立验收；`main.py report`
  是唯一写 test 读数的命令。
- 调参、选模型、早停、阈值选择全部在 train/val；正文披露“严格项目应重新切分
  留出集”。
