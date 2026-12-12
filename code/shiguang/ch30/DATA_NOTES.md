# 第 30 章数据说明（DATA_NOTES）

> 本文件只写实测数据口径与读数；代码/正文是否一致、未验证项与 test 使用次数见
> `review-record.md`。

## 来源与口径

- 复用案例圣经 §6.10 的 360 行同型号键盘合成样本；生成器与 `seed=2029` 与
  `code/shiguang/ch29/data.py` 一致，不另造数据。
- 原始 9 字段：`listing_id`、`listed_price`、`sold_price`、`condition`、
  `usage_months`、`switch_type`、`has_box`、`title`、`listed_at`。
- 派生标签：`is_deep_discount = sold_price / listed_price < 0.80`；不写回原始 9 字段。
- 特征：9 列原始特征（`listed_price`、`usage_months`、`has_box`、成色 2 列、
  轴体 3 列、`months_since_start`）；加常数列后设计矩阵 10 列。
- 切分：按 `listed_at` 排序后 60/20/20；train=216、val=72、test=72。
- 本教学样本不用于 P1 真实定价；不复现 260/280。

## 实测读数（主编代跑）

- 命令：`python main.py stats`（第 29 章代码目录）与 `python main.py check`。
- 日期：2026-12-12（主编代跑）。
- rows：360
- unique_ids：360
- id_range：`E0001 .. E0360`
- date_range：`2024-01-01 .. 2025-06-30`
- positive：100（27.8%）
- columns：`listing_id, listed_price, sold_price, condition, usage_months, switch_type, has_box, title, listed_at, is_deep_discount`
- `check: ok`

## 版本与复跑

- 试读复跑环境：Python 3.13.15、NumPy 2.5.3、pandas 2.3.3、scikit-learn 1.9.1、
  SciPy 1.18.1（读者/主编代跑）。
- `requirements.txt` 已锁上述版本；本章统一按 Python 3.13.15 复跑，不再声明
  3.12 主路径。第 29 章用 NumPy 2.5.5，本章用 2.5.3；数据读数
  360/100/216/72/72 一致，差异见 `review-record.md`。
- ch30 `python main.py split` 已由试读复跑，输出与上面读数逐项一致；
  两处不一致时应先查生成器。

## test 使用次数

- 第 29 章已把同一 test 用于规则基线的最终报告。
- 第 30 章只把 test 用于最终模型一次，不在 test 上调参、选阈值或选模型。
- 正文首次出现 test 处披露这一点；`main.py report` 是唯一写 test 读数的命令。
