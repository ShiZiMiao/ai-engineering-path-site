# 第 31 章：树模型

本目录是《AI 工程之路》基础·上第 31 章的示例代码。它复用案例圣经 §6.10 的
360 行同型号键盘合成样本，不另造数据；成交价生成式无特征交互项，但有
`clip(30, 500)` 截断和取整。

## 文件

- `data.py`：360 行样本、时间切分、6 行分裂小表、二维 XOR 示意数据；
- `features.py`：复用第 30 章 9 列特征；树模型不做缩放；
- `baseline.py`：价格基线、规则分数、验证集阈值；
- `metrics.py`：MAE/RMSE/R²、P/R/F1/ROC-AUC；
- `trees.py`：回归/分类树、规则导出、深度/叶大小曲线；
- `forest.py`：随机森林；
- `boosting.py`：sklearn `HistGradientBoosting` 主线；LightGBM 可选对照；
- `importance.py`：不纯度重要性、验证集置换重要性；
- `shap_explain.py`：`shap.TreeExplainer` 的全局/局部阅读；
- `cart.py`：L3 从零 CART 分裂与深度 2 小树；
- `tuning.py`：`TimeSeriesSplit` + Grid/Random 调参；
- `compare.py`：线性/逻辑基线 + 树/森林/GBDT 同表对照；
- `report.py`：一页模型报告；
- `main.py`：命令行入口；
- `make_figures.py`：3 组 light/dark 图；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：数据/树/分类/调参/集成/重要性/SHAP/CART/练习。

## 数据口径

- 360 行，`E0001`–`E0360`，`seed=2029`，时间窗 2024-01-01–2025-06-30；
- 分类标签 `is_deep_discount = sold_price / listed_price < 0.80`，正例 100（27.8%）；
- 按 `listed_at` 排序后 60/20/20：train=216、val=72、test=72；
- 9 列特征；树模型不做 z-score；
- 合成教学数据，不是平台真实成交；不用于 P1 真实定价。

## 安装与运行

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py split
python main.py demo_split
python main.py tree
python main.py tree_cls
python main.py depth
python main.py leaf
python main.py importance
python main.py compare
python main.py check
```

L1 至少跑 `split` / `demo_split` / `tree` / `tree_cls` / `depth` / `leaf` /
`importance` / `compare` / `check`。L2 用 base 依赖跑森林、GBDT、调参与报告：

```powershell
python main.py forest
python main.py boosting
python main.py tune
python main.py report
```

需要 SHAP 或 LightGBM 时再装 optional；它们不阻塞 L2 的 base 部分：

```powershell
python -m pip install -r requirements-optional.txt
python main.py shap
python main.py boosting_lgbm
```

L3 可选：

```powershell
python main.py cart
```

图：

```powershell
python make_figures.py
```

测试与静态检查：

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 依赖与版本

- Python 3.12；`requirements.txt` 是 L1 base 依赖，版本与第 29 章对齐。
- `requirements-optional.txt` 是 L2 可选依赖：`lightgbm==4.5.0`、`shap==0.46.0`；
  安装后先做 import smoke test，再跑 `boosting_lgbm` / `shap`。
- LightGBM 只做 L2 工具对照；未安装时 `boosting` 仍可跑，`boosting_lgbm`
  会打印 `skipped`。SHAP 主示例用 sklearn 随机森林，不依赖 LightGBM。
- SHAP 未安装时 `shap` 命令打印安装提示，`check` 打印 `shap: skipped`。

## 边界

- 不训练深度学习、不做无监督、不做 P1 真实定价；
- 不把特征重要性/SHAP 解释成因果；
- 第 29 章已用同一 test 做规则基线，第 30 章用于最终模型一次；本章第三次
  仅作教学对照，不是独立验收；严格项目应重新切分留出集；
- 树模型不保证优于线性基线；以 `compare` / `report` 的读数为准。
