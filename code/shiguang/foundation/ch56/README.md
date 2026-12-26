# 第 56 章 P3 图片理解：实验代码

本目录用 NumPy + PyTorch CPU 演示“300 张标注集 → 双标/仲裁/gold → 手填/CNN/OCR/VLM 路线对比 → 成本账 → 三卡”。

- 300 张 96×96 合成图，来自 120 个 item（每 item 2–3 张），按 item 72/24/24 切分 = 180/60/60 图。
- 4 个教学对象类别：键盘/耳机/锅具/图书；3 颜色；2 成色；文字子集 40 item / 100 图。
- `category` 沿用第 55 章 schema；平台品类只做映射表，不写进主 schema。
- **A1/A2 是构造标注模拟，不是真实人工标注**；一致率/kappa 只作流水线演示，不写成真实 IAA。
- **VLM 不调用**：只有成本模型 + 构造失败示例 + 决策表；正文不写模型名/版本/单价。
- 所有数据合成、离线；不使用真实商品图、品牌、型号或个人信息。

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch56
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py data          # 300 张/120 item/180-60-60；写 data/，并复制 summary.json 到 results/
python main.py annotate      # A1/A2 双标 + 仲裁 + gold；写 results/annotation.csv、agreement.json
python main.py seller        # 手填基线；写 results/seller.json
python main.py train         # 单 seed（2004）CNN；写 artifacts/ 与 results/train.json
python main.py train --seeds 2004,2005,2006   # L2：3 个 seed 的 val 范围
python main.py eval          # test 只评一次；写 results/eval.json
python main.py ocr           # 文字子集；写 results/ocr.json
python main.py compare       # 同一 test；OCR 只跑文字子集；写 results/routes.json
python main.py prefill       # val 定置信度阈值并报覆盖率/错误率；写 results/prefill.json
python main.py curve         # 18/36/54/72 train item 的 val 数据效率；写 results/curve.csv
python main.py cost          # 标注/训练/推理/token 成本；写 results/cost.json
python main.py cards         # 生成 DATA_CARD.md/MODEL_CARD.md 草稿
python main.py all --smoke   # CI/快速自检；只写 results/smoke/
```

`--smoke` 用临时目录生成 40 个 item，训练 1 epoch；只把指标写到 `results/smoke/`，不覆盖主读数。`config.py` 在导入时读取 `configs/p3.json`，改配置会影响运行。

## 用自己的标注替换 A1/A2

`--labelers` 接受两个 CSV（每位标注员一份），列为：

```csv
image_id,category,color,condition,text
IM0001,键盘,红色,九成新,M42
```

```powershell
python main.py annotate --labelers a1.csv,a2.csv
```

用读者自备 CSV 时，标明来源/许可/隐私，并标“读者自备标注，非构造模拟”；不要把它说成 A1/A2 构造数据。

## 预期输出（形状）

```text
items=120 images=300 text_items=40
train: items=72 images=180 text_items=24
val: items=24 images=60 text_items=8
test: items=24 images=60 text_items=8
```

具体准确率、kappa、秒数按本机复跑回填；正文表不预填未复跑的读数。

## 文件

```text
ch20/
├── data.py          # 300 图/120 item/2–3 图/文字子集/seller 字段；按 item 切分
├── annotate.py      # A1/A2 构造标注、逐维一致率/kappa、争议、仲裁、gold
├── ANNOTATION_GUIDE.md # 标注口径、边界例、锚点 item、仲裁规则
├── cnn.py           # 多任务 CNN：3 个卷积块 + GAP + 3 头；96×96
├── ocr_route.py     # 自包含 5×7 规则读字 + 白名单；只跑文字子集
├── routes.py        # seller/CNN/OCR/CNN+OCR 对比；VLM 成本模型
├── metrics.py       # 逐维/联合、Wilson、kappa、切片、item 一致性
├── cost.py          # 标注人时、推理秒/千张、VLM token 估算
├── cards.py         # 生成 DATA_CARD/MODEL_CARD 草稿
├── main.py          # data/annotate/train/eval/ocr/compare/prefill/curve/cost/cards/all
├── configs/p3.json
├── tests/
├── artifacts/       # train 产出：model.pt、config.json、labels.json
├── results/         # 运行时生成；results/smoke/ 为 smoke 输出
└── DATA_CARD.md / MODEL_CARD.md / RUNS.md / EVAL.md / FAILURES.md / CHECKLIST.md
```

## 边界

- 300 张是合成教学图，不是平台真实商品/规模；test 60 图/24 item，不报显著性。
- 不用于平台真实选型、P1/P4/客服、真实 OCR/VLM 产品对比。
- `M42`/`T08`/`305` 是虚构串；`305` 只作序列串，不进价格。
- 许可：`教学示例`（合成数据）；代码/模型许可另见 `MODEL_CARD.md`。
