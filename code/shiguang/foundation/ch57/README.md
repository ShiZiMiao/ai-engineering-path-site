# 第 57 章 扩散模型直觉：实验代码

本目录用 NumPy + PyTorch CPU 演示“1,200 张合成图 → 加噪/去噪 → 条件扩散 → CFG → 代理评测 → 成本账”。

- 1,200 张 32×32 合成图；24 个组合 = 4 类（包/鞋/杯/书）× 3 色（红/蓝/灰）× 2 背景（白/桌）；每组合 50 张。
- 按组合切分：18/3/3 = 900/150/150；test 组合先锁定，只评一次。
- 条件接口是受控模板 + 规则解析，不是自然语言理解；真实文本编码器/预训练 T2I 只在 L3/工具层。
- 不报 FID/CLIPScore；代理指标是真实 val 上的属性分类器 + 唯一属性组合/熵。
- 所有数据合成、离线；不使用真实商品图、品牌、型号或个人信息。

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch57
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

**安装只用 `requirements.txt`，不要用 `pip install -e .`**：torch CPU wheel 由 requirements 固定，editable install 会绕过它。

## 运行

```powershell
python main.py data          # 1,200 张/24 组合/900-150-150；写 data/ 与 results/summary.json
python main.py forward       # 一张图的 t=0/50/100/150/199 加噪条；写 results/samples/forward.png
python main.py train --all-null --epochs 30 --max-steps 300 --run-name l1   # L1 空条件；写 artifacts/l1、results/l1
python main.py sample --n 8 --run-name l1   # L1 采样；读 artifacts/l1，写 results/l1/samples/
python main.py train         # L2 条件训练，单 seed 2103；写默认 artifacts/model.pt、results/train.json、train_history.csv、loss_curve.png
python main.py classify      # 代理分类器 seed 2102；写 artifacts/classifier.pt 与 results/classifier.json
python main.py sample        # 无条件采样；写 results/samples/unconditional.png
python main.py cond --prompt "红色的包，白色背景"
python main.py cfg --scales 0,1,3,5,7,10
python main.py eval --split val --cfg 1 --steps 200
python main.py eval --split test --cfg 1 --steps 200   # test 只跑一次；本机未跑
python main.py cost --steps 200   # L2：DDPM 200 步
python main.py all --smoke   # CI/快速自检；写 data/smoke、artifacts/smoke、results/smoke
```

少步采样用 DDIM（L3/选做）：

```powershell
python main.py sample --sampler ddim --steps 50
python main.py eval --split val --sampler ddim --steps 50 --cfg 1
python main.py cost --steps 20,50,100 --sampler ddim
```

`--smoke` 用每组合 8 张、1 epoch、20 步 DDIM；只写 smoke 目录，不覆盖主读数。`configs/diffusion.json` 是数据/seed/模型/训练的单一配置入口。

**L1 与 L2 分目录**：L1 用 `--run-name l1`，写 `artifacts/l1`/`results/l1`；L2 用默认目录。默认目录若仍是旧 all-null 冒烟模型，`cond`/`eval`/`cost` 会拒绝加载（checkpoint 带 `all_null`），先重跑 full `train`。`sample --run-name l1` 只读 `artifacts/l1/model.pt`；不存在会直接报错，不回退默认模型。

## 预期输出（形状）

```text
combos=24 images=1200 splits={'train': {'combos': 18, 'images': 900}, 'val': {'combos': 3, 'images': 150}, 'test': {'combos': 3, 'images': 150}}
seed=2103 steps=... val_loss=...   # 具体数值按本机复跑回填
classifier val joint=...           # 具体数值按本机复跑回填
```

具体 loss、属性准确率、秒数、峰值内存按本机复跑回填；正文/表不预填未复跑的读数。

## 文件

```text
ch21/
├── config.py            # 读取 configs/diffusion.json；渲染颜色
├── data.py              # 1,200 张 32×32/24 组合/按组合切分
├── prompt.py            # 受控模板 → 属性解析；未知/歧义提示报错
├── diffusion.py         # schedule、q_sample、DDPM/DDIM、网格
├── model.py             # time/condition embedding、SmallDenoiser
├── train.py             # 噪声预测 MSE、val、checkpoint
├── classify.py          # 真实 train 上训练属性分类器；真实 val 上限
├── evaluate.py          # 条件 vs 无条件、属性准确率、唯一组合/熵
├── cost.py              # CPU 秒/步、每千张外推、峰值内存
├── metrics.py           # 准确率/混淆矩阵/唯一组合与熵
├── main.py              # data/forward/train/classify/sample/cond/cfg/eval/cost/all
├── configs/diffusion.json
├── tests/
├── artifacts/           # model.pt、classifier.pt（运行时生成）
├── results/             # summary/train/classifier/eval/cost（运行时生成）
├── DATA_CARD.md
├── MODEL_CARD.md
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 边界

- 1,200 张是合成教学图，不是平台真实商品/规模；32×32 只用于教学；读数不外推。
- 包/鞋/杯/书是教学对象类别，不是平台品类；提示是受控模板，不是自然语言理解。
- 不报 FID/CLIPScore；属性分类器是代理指标，不是人类偏好或真实文生图能力。
- 不用于真实抠图/合成/审核流程、生产选型、P1/P3/P4/客服。
- 许可：`教学示例`（合成数据）；代码/模型许可另见 `MODEL_CARD.md`。
