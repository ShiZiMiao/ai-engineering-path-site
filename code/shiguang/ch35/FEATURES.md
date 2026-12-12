# P1 特征契约（第 35 章）

> 一份写明“预测时哪些字段拿得到、怎么变换、缺失怎么办、服务哪个任务”的清单。
> 本章主交付物之一；数字与计数以 `python main.py features` 复跑为准。

## 1. 两个任务的特征边界

| 任务 | 训练样本 | 标签 | 主模型输入 |
|---|---|---|---|
| T1 参考价 | 只用已成交行 | `sold_price`（元） | 品类/型号/成色/使用月数/配件 + 缺失指示 |
| T2 风险提示 | 全部挂牌 | `risk_label`（代理） | T1 商品属性 + 价差 + 卖家历史 + 标题一致性 + 缺失计数 |

## 2. 字段清单与变换

| 字段 | T1 | T2 | 变换 | 缺失/异常处理 |
|---|---|---|---|---|
| `category` | 是 | 是 | 别名归一（`数码产品`→`数码` 等），one-hot 4 类 | 缺失 → `category_missing=1` |
| `model` | 是 | 是 | 去空格，one-hot 15 个型号 | 缺失 → `model_missing=1` |
| `condition` | 是 | 是 | 有序编码：七成新 0 / 八成新 1 / 九成新 2 / 全新 3 | 缺失 → `condition_ord=-1` + `condition_missing=1` |
| `usage_months` | 是 | 是 | 只接受 0–120；负值/240 视为异常 | 缺失/异常 → train 中位数 + `usage_missing=1` |
| `has_box` | 是 | 是 | 是/Y=1，否/N=0 | 缺失 → 0 + `has_box_missing=1` |
| `title` | 否 | 是 | 长度；型号是否出现在标题里 | 缺失 → 长度 0 + `title_missing=1` |
| `seller_tenure_days` | 否 | 是 | 数值 | 缺失 → train 中位数 + 指示 |
| `seller_hist_sales` | 否 | 是 | 数值 | 缺失 → train 中位数 + 指示 |
| `listed_price` | **否** | 仅价差 | `price_gap_ratio = listed_price / reference_price`，截到 [0,3] | 面议/0/999999 → 缺失/异常指示，gap 用 train 中位数 |
| `sold_price` | 标签 | **否** | — | 未成交为空，不填充 |
| `sold_at` | **否** | **否** | — | 事后字段 |
| `risk_label` | **否** | 标签 | — | 代理标签，不是欺诈真值 |
| `listing_id`/`seller_id` | 索引 | 索引 | — | 不进特征 |

说明：

- T1 的卖家历史、标题不进主模型：它们与成交价的生成关系弱，放进去只会加噪；
  T2 需要它们做风险判断。
- `reference_price` 是第 34 章冻结的分层中位数基线；T2 的 train/val 用同一张
  基线表，但 train 行是样本内查表、val 行是样本外查表，不是折外同源。这是基线
  规则的已知限制；T1 模型价替换不在主表，见挑战 3。
- `0`/`999999` 不静默改写成正常价格；保留“异常”指示，误差分析单独看。
- 卖家历史是独立教学快照，不是 as-of 特征；这是已知限制，不靠重切 split 修补。

## 3. 三条泄漏红线

1. **T1 不用 `listed_price`**：卖家挂牌价是“卖家的锚”，不是市场价；也不要用
   `sold_price`/`sold_at`（预测时拿不到）。
2. **T2 不用 `risk_label`**：它是标签；也不要用 `sold_price`/`sold_at`。
3. **编码/插补只在 train 上 fit**：val 只 transform；train/val 的特征列顺序、
   缺失指示、分箱边界必须完全一致。

## 4. 维度

- T1：27 列（品类 5 + 型号 16 + 条件/使用月数/配件 3 + 缺失指示 3）；
- T2：39 列（T1 27 + 标题 3 + 卖家 4 + 价差 4 + 缺失计数 1）。

## 5. 检查命令

```powershell
python main.py features
python main.py check
```

`features` 打印形状、特征数、缺失计数与泄漏检查；`check` 断言 T1/T2 特征里
没有禁用字段、没有 NaN，T1 MAE 25.918 与 T2 Recall 0.258 与第 34 章一致。
T2 的 AP 在无效价口径下为 0.206（旧口径 0.177，已同步为 0.206）。
