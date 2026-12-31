# A17 产品化：发布助手教学集数据卡

> **性质**：合成教学数据（`source=synthetic`、`license=教学示例`），由 `a17/data.py` 运行时生成；不是平台真实发布记录、真实商品照片、真实价格或真实品牌；不用于生产选型或模型能力评测；不进入平台业务读数。
> **口径**：字段、种子、规模与切分按案例圣经 §6.33 登记；其中 `risk_flags` 的四个取值与 `price_suggestion` 的构造方式为**教学夹具枚举/构造值，不是平台规则、不用于评测**。

## 1. 生成与复跑

```powershell
cd code/shiguang/track-a/a17
python main.py data
```

- 生成器：`code/shiguang/track-a/a17/data.py`；`gen_seed=3021`、`split_seed=3022`。
- 产物：`data/drafts.jsonl`、`data/summary.json`、`data/images/PA0001.png`–`PA0060.png`（16×16 合成 PNG，带一条 `tEXt` 注释用于演示元数据清理）。
- 计数、切分与分布以 `data/summary.json` 为准；`data/` 已被 `.gitignore` 忽略，不提交。

## 2. 规模与字段

| 项 | 设定 |
|---|---|
| 规模 | 60 条草案 `DA0001–DA0060` + 60 张合成图 `PA0001–PA0060` |
| 字段 | `draft_id, item_id, image_id, attr_category, attr_color, attr_condition, title_draft, desc_draft, price_suggestion, risk_flags, human_decision, split` |
| 切分 | 按 draft 36/12/12（`train`/`dev`/`test`），`split_seed=3022`；test 只评一次 |
| gold | `human_decision`（`accept`/`edit`/`reject`）+ `risk_flags` |
| 许可 | `license=教学示例`；`source=synthetic`；无真实个人信息、无真实品牌/型号 |

## 3. 字段口径

- `attr_category`/`attr_color`/`attr_condition`：`attr_category` 取教学商品的平台的品类（数码/图书/生活用品/家具，沿用教学商品字段），`attr_color`/`attr_condition` 取教学颜色与成色口径；不是平台商品类目体系，也不是图片理解教学集的键盘/耳机/锅具/图书四类教学对象类别。
- `title_draft`/`desc_draft`：教学构造的草稿文本，不是真实 OCR/VLM/LLM 输出。
- `price_suggestion`：整数元区间内的**教学构造值**（每个教学商品一个固定区间，由生成器随机取值）；不实现定价公式、不声称来自任何定价模型、不用于评测、不自动覆盖卖家价格。
- `risk_flags`：固定教学枚举——`low_quality_image`、`attr_mismatch`、`price_outlier`、`suspicious_title`；**不是平台风险规则**，不写入案例圣经。
- `human_decision`：教学构造的 gold，用于练习“建议不是决定、人工决策留痕”，不是真实卖家行为统计。
- `split`：按 draft 切分，同一 draft 的图片随 draft 进同一 split。
- 图片元数据清理：PNG 去 `tEXt`/`zTXt`/`iTXt`，JPEG 去 APP1/APP2/COM，WebP 去 EXIF/XMP/ICCP；合成 PNG 自带一条 `tEXt` 注释用于演示清理。

## 4. 不适用与边界

- 不是图片理解标注集（不复用 300 张标注集的图与读数），不是 P3；不评估任何识别/生成模型。
- 不是平台真实发布数据、真实图片、真实价格或真实卖家行为；不写榜单、准确率或业务转化结论。
- 夹具（`fixtures/`）与阈值、配额、保留期、灰度比例均为测试用示例参数，不是平台规则、SLO 或发布决定。
