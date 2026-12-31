# 第 30 章代码审查记录（线性回归与逻辑回归）

## 意图

把第 26 章的梯度、第 27 章的过拟合/最小二乘、第 28 章的特征/缩放、第 29 章的
指标/CV，落成两个能从零实现、能与 sklearn 对照的模型；再用正则化 +
`TimeSeriesSplit` + Grid/Random 做第一次调优。数据复用案例圣经 §6.10 的 360 行
样本，不另造数据。

## 改动

- 新增 `code/shiguang/foundation/ch30/`：
  - `data.py`：复用 360 行样本、时间切分、3 行手算小表；
  - `features.py`：9 列特征、z-score、常数列（10 列设计矩阵）；
  - `linear.py`：从零线性回归、`standardize=False` 失败开关、闭式解（L3）；
  - `logistic.py`：Sigmoid、交叉熵、从零逻辑回归；
  - `baseline.py`：规则分数、价格基线、验证集阈值选择；
  - `sklearn_compare.py`：`LinearRegression` / `LogisticRegression` / `Pipeline`；
  - `tuning.py`：`TimeSeriesSplit` + Grid/Random；
  - `report.py` / `main.py`；
  - `make_figures.py`：3 组 light/dark 图；
  - `practice.py`、`tests/`；
  - `README.md`、`DATA_NOTES.md`、`REPORT.md`、`CHECKLIST.md`、`CASE_BIBLE_6_11.md`、
    `requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-upper/30-linear-logistic-regression.qmd`。
- 新增 `book/assets/images/ch30/` 下 3 组 6 个 SVG（概念示意；`make_figures.py`
  可在本机重新生成）。
- 更新 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、
  `.github/workflows/ch30.yml`。
- 未改 `code/shiguang/foundation/ch29/`、`docs/case-shiguang.md` 或其他章正文。

## 数据事实（主编/试读代跑）

- 第 29 章 `python main.py stats`：rows=360，unique_ids=360，`E0001 .. E0360`，
  2024-01-01 .. 2025-06-30，positive=100（27.8%），10 列（含派生标签）。
- 第 29 章 `python main.py check` → `check: ok`。
- ch30 `python main.py split`：360/100/27.8%，train=216，val=72，test=72。
- 第 29 章已把同一 test 用于规则基线报告；本章只用于最终模型一次，不在 test
  上调参、选阈值或选模型。正文首次出现 test 处已披露。

## 已运行（主编本机，Python 3.12.10）

环境：Python 3.12.10 / NumPy 2.5.5 / pandas 3.1.2 / scikit-learn 1.10.0 / SciPy 1.18.1。
读数与正文一致：`linear` 15.526/19.930/0.933、`logistic` 0.750/0.545/0.600/0.571/0.838、
`tune` 阈值 0.288 时 F1 0.636、`check` ok。

- `python main.py split`：360 行、100 正例、216/72/72。
- `python main.py demo`：线性 MSE 0.333、梯度 −0.667/−2.000；逻辑 CE 0.440、
  梯度 0.167/−0.179。
- `python main.py linear`：iterations=759；从零/sklearn MAE 10.323、
  RMSE 12.449、R² 0.974；基线 15.526/19.930/0.933。
- `python main.py logistic`：iterations=5000（达到上限，未确认收敛）；
  Acc/P/R/F1/AUC = 0.750/0.545/0.600/0.571/0.838。
- `python main.py sklearn`：逻辑回归标准化系数 `listed_price=-0.496`、
  `usage_months=+0.900`。
- `python main.py tune`：Grid CV AUC 0.889±0.035，最佳 `C=0.001`；
  验证集 AUC 0.812；阈值 0.5 时 F1=0，按 F1 选阈值 0.288 时 F1=0.636。
- `python main.py check` / `closed_form`：通过；闭式解与 GD 预测
  `max_abs_diff=0.000`。
- `python main.py report`：试读复跑报 `KeyError: 'roc_auc'`；已让
  `threshold_by_f1` 补 `roc_auc`，但修复后未再跑，`exports/model_report.md`
  未生成；不再声称 `test_auc=0.918`。
  本轮未实际写 `exports/`。
- `ruff check --no-cache .` / `ruff format --check --no-cache .`：试读环境通过；
  主编用 0.17.1 抽检指 `report.py` 的 f-string 引号，已在 `report.py` 预计算
  消除对应行。

## 已核对（静态）

- `data.py` 的生成顺序、seed、字段、标签与 ch29 `data.py` 逐行一致；
  `load_data()` 使用 `int(round(n*0.6))` 与 `int(round(n*0.2))`，得到 216/72/72。
  试读代跑 ch29 `stats`/`check` 与 ch30 `split`，读数一致。
- `features.py` 9 列特征：成色以“八成新”、轴体以“青轴”为基准，避免与截距共线；
  加常数列后 10 列。
- `linear.py` / `logistic.py` 的梯度公式与中心差分测试一致；训练时标准化，预测
  时换回原始单位（线性）或概率（逻辑）。
- `tuning.py` 用 `TimeSeriesSplit`，不是随机 KFold；预处理在 `Pipeline` 内，
  CV 每折只在自己的训练段拟合缩放。
- `main.py report` 是唯一写 test 读数的命令；`linear`/`logistic`/`tune` 只看验证集。
- 正文公式 8 条；决策边界与 `C=1/λ` 用行内文字，不另占展示公式。
- 正文 CJK 8,300（含章首；目标 8,000、上限 8,300；`grep` 汉字口径）。
- 正文数字：360/100/27.8%/216/72/72 与试读代跑一致；线性 10.323/12.449/0.974、
  基线 15.526/19.930/0.933、逻辑 0.750/0.545/0.600/0.571/0.838、调优
  0.889±0.035 均来自试读复跑；3 行小表的 MSE、梯度、Sigmoid、交叉熵为手算值。
- 静态 grep：未发现“显然/易得/众所周知/模型回归评测”。

## G1–G8 自检

| 门 | 状态 | 说明 |
|---|---|---|
| G1 结构 | 静态通过 | 7 个编号节 + 章末块；前置/概念/层级/跨章引用已核对；`_quarto.yml` 已登记。 |
| G2 代码 | 部分通过 | 试读环境跑通 `split/demo/linear/logistic/sklearn/tune/check/closed_form`，核心读数已回填；`pytest`/`compileall`/`report` 实际写盘/`figures` 未跑。 |
| G3 事实 | 部分通过 | 360/100/27.8%/216/72/72 与试读代跑一致；线性/逻辑/调优读数已回填；sklearn 1.9.1、SciPy 1.18.1 已锁定；统一按 Python 3.12.10。 |
| G4 教学 | 静态通过 | 核心概念簇 3 个；L1→L2→L3；练习三档；未用禁用词；调优 F1=0 已接上阈值解释。 |
| G5 一致 | 静态通过 | 术语、案例字段、特征列、代码风格与第 27–29 章一致；未改其他章。 |
| G6 工程 | 部分通过 | 文件/测试/CI 已写；试读环境 `ruff check`/`format --check` 通过；`pytest`/`compileall`/CI 未跑；版本已锁 `requirements.txt`。 |
| G7 时效/算力 | 通过 | 原理层/工具层已标；CPU/4 GB/无 GPU/无 API key；官方链接已给。 |
| G8 AI 审查 | 部分通过 | 本文件记录已运行/未运行项；练习测试负梯度已修，新增非 skip 方向测试；未跑项仍不签通过。 |

## 未验证 / 风险

- **pytest/compileall/CI**：试读环境未安装 pytest；`compileall`、`ch30.yml`、`quarto render` 未跑。G2/G6 仍有未验证项。
- **环境版本**：本章统一按 Python 3.12.10 / NumPy 2.5.3 / pandas 2.3.3 /
  scikit-learn 1.9.1 / SciPy 1.18.1；`requirements.txt` 已锁该组合。与 ch29 的
  NumPy 2.5.5 差异已登记；不再保留 3.12 主路径。
- **图是概念示意**：`book/assets/images/ch30/` 的 SVG 为手写概念图；`make_figures.py` 未运行，未与 SVG 做像素级对照。
- **`linear_fail` 发散阈值**：lr=0.5 是否发散未单独记录；正文已写“未发散试 1.0”，不写具体损失。
- **分类规则基线**：`baseline.py` 已实现并在 `report` 输出；正文表 30.3 不硬写其未复跑 P/R/F1，只给回归基线与模型读数。
- **测试集复用**：第 29 章已用过同一 test；本章按裁决披露，但严格项目应重切。正文不写“P1 重新切分”这类未登记事实，只写“本教学样本不用于 P1 真实定价”。
- **`class_weight` 与阈值**：正文用一句话区分；未展开代价敏感学习，留给方向 B。
- **案例圣经 §6.11**：按裁决不直接改文件，登记文本随交付提交，由主编登记；§6.10 一字未动。

## 待复核（复跑后）

1. `pytest`/`compileall`/`ch30.yml`/`quarto render` 是否通过；未通过项逐条修。
2. `python main.py report` 实际写 `exports/model_report.md`；核对规则基线行与
   阈值行是否与 `REPORT.md` 示例一致。
3. `python make_figures.py` 是否生成 6 个 SVG；与手写概念图是否一致。
4. `linear_fail`（未标准化 + lr=0.5）是否发散；若未发散，试 1.0 并记录。
5. 在 Python 3.12.10 + `requirements.txt` 复跑，确认 360/100/216/72/72 与
   正文读数不漂移；若漂移，按新读数回填并报主编。
6. 正文 CJK 已静态计 8,300；`quarto render` 后复核图注/锚点与最终排版。
