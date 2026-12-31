# 第 55 章 多模态：实验代码

本目录用 NumPy + PyTorch CPU 演示“图文双塔 → 对称 InfoNCE → 零样本分类 → 属性表 → OCR-lite”。主线是**自训小 CLIP**，不是预训练大模型；所有图像都是合成教学图。

- 主集：480 张 64×64 合成图，24 个组合（4 品类 × 3 颜色 × 2 成色），按 combo 18/3/3 切分。
- OCR 子集：108 张，train/val/test = 60/30/18；OCR-lite 只识别固定 5×7 字模，不是真实 OCR 引擎。
- confound：单独目录的一次消融，不进主训练集。
- 与第 56 章 P3 的 300 张标注集分离；P3 只能复用 `artifacts/` 的 schema、模板、checkpoint 与 `eval.py`，不得引用本章读数。

## 文件

```text
ch19/
├── data.py          # 生成主集/OCR 子集/confound；写 PNG + CSV
├── textenc.py       # 字符级文本编码器
├── imageenc.py      # SmallCNN（主线）+ SmallViT（--encoder vit，L3）
├── clip.py          # 对称 InfoNCE、训练、图文检索、零样本
├── attrs.py         # 属性表、混淆、线性探测、confound 对照
├── ocr.py           # 检测→切分→模板匹配；退化评估
├── metrics.py       # Recall@k、accuracy、confusion
├── eval.py          # P3 接口：加载 artifacts，输出属性表
├── config.py        # 读取 configs/multimodal.json；候选 caption
├── main.py          # data/train/zeroshot/attrs/confound/ocr/all
├── configs/multimodal.json
├── artifacts/       # train 产出：model.pt、config.json、labels.json
├── tests/
└── results/         # 运行时生成；results/smoke/ 为 smoke 输出
```

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch55
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py data          # 生成 480 张主集 + 108 张 OCR + confound；写 data/、results/summary.json
python main.py train         # 单 seed（1903）；写 artifacts/ 与 results/seeds/
python main.py train --seeds 1903,1904,1905,1906,1907   # 5 个训练 seed
python main.py zeroshot --all-seeds                     # 检索 + 零样本；per-seed + 范围
python main.py attrs --all-seeds --head zero             # 零样本属性表
python main.py attrs --all-seeds --head linear           # 线性探测（5 seed）
python main.py confound      # balanced vs confound（数据生成 1909；模型初始化同为 1903）
python main.py ocr           # OCR-lite 退化；test 18 张
python main.py all --smoke   # CI/快速自检；写 results/smoke/
```

预期输出是日志与 CSV，不是固定数字：

```text
INFO main=480 combos=24 splits={'train': 360, 'val': 60, 'test': 60}
INFO ocr=108 splits={'train': 60, 'val': 30, 'test': 18}
INFO seed=1903 encoder=cnn final_loss=0.995624 val_loss=2.857658
INFO joint across seeds: {'mean': 0.7733, 'min': 0.6667, 'max': 0.9833}
```

表 19.2/19.3/19.5 的准确率、loss、R@1/5 来自 `results/` 的 5 seed 复跑，表 19.4 是 seed 1903；表 19.6 的 clean-only 路径已跑，test exact 0.2222。

主要产物：`train_log.csv`（train/val loss）、`zeroshot.csv`、`zeroshot_by_combo.csv`、`zeroshot_range.csv`、`zeroshot_predictions.csv`、`attrs_zero.csv`、`attrs_zero_confusion_<seed>.json`、`attrs_linear.csv`、`attrs_linear_by_size.csv`、`ocr.json`、`confound.json`。

## 读法与边界

- L1：`data` + 单 seed `train` + `zeroshot`；只读 R@1/5 与零样本逐维/联合准确率。
- L2：5 seed `train` + `zeroshot --all-seeds` + `attrs --all-seeds --head zero|linear` + `ocr` + 工程门。
- L3：`--encoder vit` 已做 smoke 实跑（见 RUNS）；SigLIP 对照、预训练 CLIP 对照仓库未提供可执行实现（仅文档说明，属读者扩展/方向册范围）。

数据不是拾光集市真实商品图；不写价格、品牌、真实型号。OCR 的 `K87`/`B12`/`199` 是虚构教学字符串，`199` 只作型号/序列串，不进 `price` 字段。

## P3 接口（第 56 章）

1. `artifacts/labels.json`：`category`/`color`/`condition` 的取值与顺序。
2. `artifacts/config.json`：3 个文本提示模板与默认模板。
3. `artifacts/model.pt` + `config.json` + `labels.json`：checkpoint 三件套。
4. `eval.py`：`python eval.py --images <dir> --out predictions.csv`。

P3 可只用 schema/模板，或走 CNN/VLM 路线绕开 CLIP；不得引用本章读数。

## 未验证

代码、测试、SVG 与正文已做静态核对；运行读数见 `results/`、`RUNS.md` 与 `CHECKLIST.md`。
