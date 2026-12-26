# 第 6 章代码审查记录（CNN 与视觉任务）

> 状态：**内容评审通过；L2 工程门由调度方本机实跑通过（2026-12-14），CI 未跑**。
> 主编复核 `ruff`/`format`/`pytest`、代码启动、`shapes`/`smoke`/训练命令通过；
> 训练读数已按复核结果填入；test loss=0.3255、acc=0.989、per-class、混淆矩阵已填。

## 意图

用运行时生成的 32×32 三分类合成商品图，把卷积/池化/感受野/小 CNN 训练/
数据增强拆成可运行、可对照的最小闭环。主线 CPU-only；不依赖 torchvision，
不写 GPU/API/模型能力结论。

## 改动

- 新增 `code/shiguang/foundation/ch42/`：
  - `data.py`：合成图生成、分层切分、`ImageDataset`、`make_loaders`；
  - `augment.py`：纯 tensor 的 flip/crop/brightness/contrast；
  - `model.py`：`FlattenMLP`、`SmallCNN`、形状/参数报告；
  - `ops.py`：输出尺寸、手写卷积/max pooling、感受野；
  - `train.py`：`TrainConfig`、五步循环、混淆矩阵、best-val 恢复；
  - `main.py`：`shapes`/`baseline`/`train`/`compare`/`smoke`；
  - `practice.py`：必做 TODO 1–6 + L3 TODO 7–8；
  - `tests/`：数据、增强、模型、算子、训练、练习 skip；
  - `make_figures.py`：图 6.1–6.3 的 light/dark SVG 生成器；
  - `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`requirements.txt`、
    `pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-lower/06-cnn.qmd`（8 节 + 章末块）。
- 新增 `book/assets/images/chl06/` 三组 6 个 SVG；图 6.4 为正文 Mermaid。
- 新增 `.github/workflows/chl06.yml`。

## 静态核对

- 数据：每类 300 张，train/val/test=120/90/90（360/270/270）；`data_seed=606`、
  `split_seed=17`；增强只在训练集。
- 模型：`FlattenMLP=196867`、`SmallCNN=6243`；输出均为 `(N,3)` logits。
- 形状：Conv1 `(8,32,32)`、Pool1 `(8,16,16)`、Conv2 `(16,16,16)`、
  Pool2 `(16,8,8)`、Conv3 `(32,8,8)`、GAP `(32,1,1)`、Head `(3)`。
- 感受野：`[3,4,8,10,18]`；GAP 理论 46，按输入截断 32。
- `CrossEntropyLoss` 接收 logits `(N,3)` 与 labels `(N,)` long；模型不套 softmax。
- test 只通过 `train --test` 读一次；`baseline`/`compare` 不碰 test。

## 未验证

- 作者未执行 `python main.py shapes`/`baseline`/`train`/`compare`/`smoke`；
  主编复核 `shapes`/`smoke`/训练命令通过、代码可启动。
- 调度方本机实跑：`ruff check`（All checks passed）、`ruff format --check`（18 files）、`python -m compileall -q .`（退出码 0）、`python -m pytest -q`（22 passed / 8 skipped）；README 五条命令逐条跑通：MLP `0.464/0.519/11`、CNN `0.967/0.967/8`、`train --test` 输出混淆矩阵。
- 未执行 `quarto render`；Mermaid 图 6.4 未查 `mermaid-js/flowchart-v2/SVG`；
  未做双主题目检。
- 图 6.1/6.2 由 `make_figures.py` 生成但未目检；图 6.3 为手绘四输入版。
- `.github/workflows/chl06.yml` 未在 Actions 实跑；Linux/macOS 未验证。
- 训练读数已填（MLP/CNN 与增强 3-seed）；test loss=0.3255、acc=0.989、per-class=`[0.9778,1.0,0.9889]`、混淆矩阵=`[[88,0,2],[0,90,0],[0,1,89]]`。
- 未 commit、未发布；`_quarto-publish.yml`、`published.txt` 未改。

## 残余风险

- 默认配置为 360/270/270，复核 none 为 `0.9210±0.0778`；若换机器仍饱和，
  记录实际配置并另开实验，不在正文给单参数 fallback。
- 手写 SVG 的字体/布局可能与 `make_figures.py` 生成版略有差异；以渲染
  目检为准。
- `compare` 的 3 seeds 只是描述统计，不是置信区间；正文已写明。
