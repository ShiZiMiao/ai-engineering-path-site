# 数据卡：第 56 章 P3 图片理解教学标注集

> 教学示例，不是平台真实数据。A1/A2 是构造标注模拟，不是真实人工标注；
> 一致率/kappa 只作流水线演示，不写成真实 IAA。

## 1. 来源与许可

- 来源：`code/shiguang/foundation/ch56/data.py` 运行时生成；不抓取、不下载图片、不调用外部模型。
- 生成 seed：`gen_seed=2001`；标注模拟 seed：`label_seed=2003`；训练 seed：2004, 2005, 2006。切分是确定性分层构造，不用随机种子。
- 许可：`教学示例`；无第三方数据许可；无真实个人信息、真实品牌/型号。
- 文字串 `M42`/`T08`/`305` 为虚构；`305` 只作序列串，不进价格字段。

## 2. 规模与切分

- 规模：120 个 item；300 张 96×96 图；文字子集 40 item / 100 图。
- 切分：按 item 72/24/24 = 180/60/60 图；同一 item 的 2–3 张图不跨 split；test 60 图/24 item。
- 类别：键盘、耳机、锅具、图书；颜色：红色、蓝色、灰色；成色：九成新、八成新。
- `category` 是教学对象类别；平台品类只做映射表（键盘/耳机→数码，锅具→生活用品，图书→图书），不写进主 schema。

## 3. 字段

- `item_id`、`image_id`、`category`、`color`、`condition`、`text`、`view`、`lighting`、`blur`、`occlusion`、`split`。
- `seller_*` 是构造的卖家手填基线，不是平台真实填写准确率。
- 不设 `price`、品牌、真实型号。

## 4. 标注与 gold

- 标注指南见 `ANNOTATION_GUIDE.md`；A1/A2 全量双标 300 张；边界样例注入可控分歧；争议仲裁 → `gold`。
- `truth` 是生成参数，只用于审计标注质量；`gold` 是仲裁产物。训练/评测读 `annotation.csv` 的 gold，不读 `items.csv` 的 truth。
- 争议：134 张；争议率 0.4467。
- category：raw agreement 0.9200；kappa 0.8933；n=300。
- color：raw agreement 0.8067；kappa 0.7100；n=300。
- condition：raw agreement 0.7633；kappa 0.5442；n=300。
- text：raw agreement 0.9200；kappa 0.8639；n=100。

## 5. 已知偏差与不适用

- 合成图只模拟视角/光照/背景/模糊/遮挡，不代表真实商品拍摄条件。
- 300 张/120 item 不是平台规模；60 图 test 的区间很宽，不报显著性。
- 不适用：平台真实商品/规模；真实标注团队一致性；CNN/CLIP/VLM 能力评测/榜单；生产选型；P1/P4/客服。

## 6. 维护

- `python main.py data` / `python main.py annotate` 复跑；计数以 `results/summary.json` 为准。
- 换参数/实现要重跑并同步 `docs/case-shiguang.md` §6.24、本卡与正文表。
