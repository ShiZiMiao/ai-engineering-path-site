# 第 29 章教学数据说明

> 本节是**教学数据说明**，不是正式数据卡。平台层面的登记见 `docs/case-shiguang.md` §6.10。

## 1. 来源与规模

| 项 | 内容 |
|---|---|
| 名称 | 第 29 章模型评估教学样本（同型号键盘，干净版） |
| 生成代码 | `data.py`，`np.random.default_rng(2029)`，运行时生成，不落盘 |
| 规模 | 360 行；`listing_id` 为 `E0001`–`E0360` |
| 时间窗 | 2024-01-01–2025-06-30（18 个自然月） |
| 字段 | `listing_id`、`listed_price`、`sold_price`、`condition`、`usage_months`、`switch_type`、`has_box`、`title`、`listed_at` |

## 2. 生成方式

1. 在时间窗内随机抽 360 个上架日；
2. 抽 `listed_price`（150–500 元）、成色、轴体、配件与使用月数；
3. 按 §6.9 同一生成式计算 `sold_price`：
   `clip(round(0.85×listed_price + condition_bonus + switch_bonus + 8×[has_box=是] − 0.4×usage_months − 0.6×months_since_start + N(0,12)), 30, 500)`；
4. 生成标题；
5. 不注入缺失/异常/重复/别名。

`condition_bonus`：八成新 −12、九成新 0、全新 +18；`switch_bonus`：青轴 0、红轴 +5、茶轴 +3、静音红轴 +10。0.85、8、0.4、0.6、12 都是教学参数，不是平台规则。

## 3. 标签与规则基线

- 回归标签：`sold_price`。
- 分类标签（派生，不写入原始 9 字段）：
  `is_deep_discount = 1 if sold_price / listed_price < 0.80 else 0`。
  0.80 是教学分界，不是平台规则；目标正例 20–25%，可接受 10–35%。
- 分类规则分数：
  `rule_score = 0.4×usage_months − 8×has_box − 6×condition_ord`；
  `has_box` 是=1/否=0，`condition_ord` 八成新=0/九成新=1/全新=2；权重是教学规则，不是拟合参数。
- 回归规则基线：`pred_price = 0.85×listed_price`；均值基线作对照。

## 4. 边界

- 合成教学数据，不是平台真实成交/规模；
- 只含已成交挂牌，不代表成交率，存在样本选择偏差；
- 不写入 `products.csv` / `orders.csv`，不改案例圣经 §6.1 五字段；
- `E` 前缀与 §6.7/§6.8/§6.9 不互通；`seed=2029` 与 §6.9 的 42 不同；
- 不改 §6.8 的 180–420 价格范围；
- 0.85/0.80/规则权重不是平台规则；不复现 260/280；
- 不用于 P1 真实定价；无真实个人信息。

## 5. 复跑

```powershell
python main.py stats
python main.py cv
```

正例数、比例、每折正例数与指标读数以实际输出为准；正文不写未复跑的精确计数。
