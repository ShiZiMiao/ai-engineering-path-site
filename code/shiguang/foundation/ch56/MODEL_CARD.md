# 模型卡：第 56 章 P3 属性分类（多任务 CNN）

> 教学示例；许可 `待确认`。模型只在合成教学图上训练/评测，不外推为平台能力。

## 1. 任务与数据

- 任务：从 96×96 商品图预测 `category` / `color` / `condition` 三个属性；OCR 路线单独读文字子集。
- 训练数据：120 item / 300 图中的 train split（72 item / 180 图）；标签读 `annotation.csv` 的 gold。
- 数据卡：见 `DATA_CARD.md`。

## 2. 架构与训练

- 架构：3 个卷积块（16/32/64）+ BatchNorm + ReLU + MaxPool + GAP；3 个线性头。
- 训练 seed：2004；epochs=25。
- 增强：亮度/对比度/裁剪；不做水平翻转（文字会反）。
- 复现：`python main.py data && python main.py annotate && python main.py train && python main.py eval`。
- `train` 默认单 seed；`train --seeds 2004,2005,2006` 跑 3 个 seed 的 val 范围。

## 3. 评测

- test 联合 exact：0.6000（95% Wilson 0.4737–0.7143）。
- 逐维准确率：{"category": 0.9, "color": 1.0, "condition": 0.65}。
- best val 联合 exact：0.5500；test n=60。

## 4. 路线与限制

- 路线对比见 `results/routes.json`；成本见 `results/cost.json`。
- VLM 未实测：只有成本模型 + 构造失败示例 + 决策表，不写准确率数字。
- 限制：合成图、样本小、test 60 图/24 item；不能外推为真实商品/规模；不用于生产选型。
- 许可：`待确认`；复用前请向作者确认。
