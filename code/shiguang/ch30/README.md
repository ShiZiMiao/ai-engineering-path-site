# 第 30 章：线性回归与逻辑回归

本目录是《AI 工程之路》基础·上第 30 章的示例代码。它复用案例圣经 §6.10 的
360 行同型号键盘合成样本，不另造数据。

## 文件

- `data.py`：复用 360 行样本、时间切分、3 行手算小表；
- `features.py`：9 列特征、z-score、常数列（设计矩阵 10 列）；
- `linear.py`：从零线性回归（批量梯度下降）与 L3 闭式解；
- `logistic.py`：Sigmoid、交叉熵、从零逻辑回归；
- `baseline.py`：规则分数、价格基线、验证集阈值选择；
- `sklearn_compare.py`：`LinearRegression` / `LogisticRegression` / `Pipeline` 对照；
- `tuning.py`：`TimeSeriesSplit` + `GridSearchCV` / `RandomizedSearchCV`；
- `report.py`：一页模型报告；
- `main.py`：命令行入口；
- `make_figures.py`：3 组书内图，light/dark；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：pytest；`test_practice.py` 默认 skip。

## 数据口径

- 360 行，`E0001`–`E0360`，`seed=2029`，时间窗 2024-01-01–2025-06-30；
- 分类标签 `is_deep_discount = sold_price / listed_price < 0.80`，正例 100（27.8%）；
- 按 `listed_at` 排序后 60/20/20：train=216、val=72、test=72；
- 合成教学数据，不是平台真实成交；不用于 P1 真实定价。

## 运行

在 PowerShell 中，从本目录开始：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py split
python main.py demo
python main.py linear
python main.py linear_fail
python main.py logistic
python main.py sklearn
python main.py tune
python main.py report
python main.py check
python make_figures.py
python -m compileall -q .
ruff check .
ruff format --check .
pytest
```

L1 至少跑 `split` / `demo` / `linear` / `logistic` / `sklearn`；L2 再跑 `tune` /
`report` / `check` 与测试、lint。`report` 运行后生成 `exports/model_report.md`
（运行产物，不入 Git）；仓库内 `REPORT.md` 是报告模板（含试读已知值）。

## 依赖

`requirements.txt` 已按试读复跑环境锁定：Python 3.13.15、NumPy 2.5.3、
pandas 2.3.3、scikit-learn 1.9.1、SciPy 1.18.1。第 29 章用 NumPy 2.5.5；
本章的 2.5.3 差异与数据读数一致性见 `review-record.md`。不再需要“安装后
pip freeze 回填”。

## 边界

- 不训练树模型、不做 SHAP、不做无监督、不引 PyTorch；
- 不把系数解释成因果；
- 概率输出不保证校准；校准见第 29 章 L3；
- `class_weight` 只作工具层旋钮，不是平台策略；
- 本教学样本不用于 P1 真实定价。
