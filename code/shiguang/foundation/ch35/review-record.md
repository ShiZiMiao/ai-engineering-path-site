# 第 35 章代码审查记录

- 日期：2026-12-12
- 范围：`code/shiguang/foundation/ch35/` 的特征、模型、对比、误差分析、命令行与测试。
- 当前状态：**本地通过；CI 首跑待验证，G6 暂不签**。主编在本机 Python 3.12 + `.venv`（numpy 2.5.5 / pandas 3.1.2 / scikit-learn 1.10.0 / matplotlib 3.11.2 / pytest 9.2.0 / ruff 0.17.1）实跑全部命令，结果见下节；`.github/workflows/ch35.yml` 首次 push/PR 绿色后再签。

## 意图

把第 34 章的 P1 章程接成一条可复跑管线：T1/T2 特征契约、基线/线性/树对比、
消融、切片与 badcase 误差分析；不重讲模型原理，不碰 test。

## 改动

- 从第 34 章复制 `data.py`/`split.py`/`metrics.py`/`baseline.py`/`checks.py`
  与数据/指标/基线测试，保证同 seed、同切分、同基线读数；
- 新增 `features.py`：T1 27 列（商品属性 + 缺失指示）、T2 39 列（加价差/卖家/
  标题/缺失计数）；one-hot/插补参数只在 train 上 fit；
- 新增 `models.py`：线性/逻辑、随机森林、HistGBM，固定超参与 seed；
- 新增 `compare.py`：基线/模型对比、消融、容量扫描、单条延迟；
- 新增 `analysis.py`：切片、残差、badcase、配对 bootstrap、seen/unseen seller；
- 新增 `main.py` 六个子命令与 `make_figures.py`；
- 新增 `practice.py` 三个 TODO 与对应默认 skip 测试；
- 新增 `FEATURES.md`/`EXPERIMENT_LOG.md`/`ERROR_ANALYSIS.md`/`README.md`/
  `CHECKLIST.md`；
- 新增 `.github/workflows/ch35.yml`：lint/format/compile、`features`/`compare`/
  `ablation`/`errors`/`capacity`/`check`、pytest 与图生成 smoke。

## 我跑了什么

- **已由主编在本机执行**：`python main.py features/compare/ablation/errors/capacity/check/figures`、`make_figures.py`、`pytest`、`ruff check`、`ruff format --check`、`compileall` 全部跑通，读数见「已运行」一节。
- 起草阶段缺的执行权限已由主编本机补齐；执行门结果见「已运行」一节。

## 我查了什么

- 数据口径与案例圣经 §6.14 一致；第 34 章数据/切分/指标同源复制；
  `baseline.py` 的 T2 风险分增加无效价按缺失处理（T1 基线不变）；
- T1 特征不含 `listed_price`/`sold_price`/`sold_at`/`risk_label`；
- T2 不含标签/事后字段；价差只来自第 34 章基线参考价；
- `risk_label` 仍是代理标签，未写成欺诈真值；
- 卖家历史写明“快照、非 as-of”；未做公平性结论；
- 未写真实平台数据、真实个人信息、平台规则。

## 发现与修复（静态）

- `main.py` 的禁用字段元组过长：抽成 `_T1_FORBIDDEN`/`_T2_FORBIDDEN`；
- `compare.py` 导入顺序与长签名：已按 ruff 行宽拆分；
- `analysis.py` 未使用的 `recall_at_capacity` 导入：已删；
- `test_features.py` 未使用的 pandas 导入与长断言：已删/拆分；
- `test_practice.py` 标题长度用例改为 ASCII，避免中文字符计数歧义；
- `main.py` 未使用的 `build_matrix`/`prepare`/`price_band_summary` 导入：已删。

## 已运行（主编本机实跑，Python 3.12 + `.venv`）

- `python -m pytest` → **40 passed, 3 skipped**
- `ruff check .` → All checks passed
- `ruff format --check .` → `26 files already formatted`（**20 个 `.py` + 6 个 `.md`**：CHECKLIST/README/ERROR_ANALYSIS/review-record/FEATURES/EXPERIMENT_LOG；ruff 0.17.1 会连 Markdown 代码围栏一起检查）
- `python -m compileall -q .` → 通过
- `python main.py check` → `baseline_mae: 25.918`、`risk_recall_at_5pct: 0.258`、`check: ok`
- `python main.py features` → `leakage t1: ok`、`leakage t2: ok`；缺失 `category 0 / model 204 / condition 256 / usage_months 151 / has_box 115 / title 119`
- `python main.py compare` → T1 baseline MAE 25.918、linear 26.955（RMSE 36.220 / P95 75.644）、forest 20.605、hist 20.118（RMSE 30.037 / P95 64.948 / p95 5.817ms）；T2 baseline recall 0.258 / ap 0.206 / p95 0.020 ms；logistic 0.226；forest 0.129；hist 0.065（val，736 条）
- `python main.py ablation` → T1 去型号 20.118→49.255、去缺失 20.118→20.282、去使用月数+配件 20.118→20.726、去成色 20.118→21.813；T2 去价差/卖家/型号 0.226、去标题 0.097
- `python main.py capacity` → 0.08/59/0.258、0.10/74/0.290
- `python main.py figures`、`make_figures.py` → 生成 `fig-35-2-error-by-price-{light,dark}.svg`，四段各 n=67
- `python main.py errors` → 修复后正常输出切片、badcase 与配对 bootstrap（T1 −5.800，区间 [−8.636, −2.952]）

修复记录：`compare.py` 把选型函数改名为 `select_price_model` / `select_risk_model`（并新增 `best_primary_*`）后，`main.py` 与 `make_figures.py` 仍导入旧名，`errors` 与 `make_figures.py` 直接 ImportError；已改为导入 `best_primary_price_model` / `best_primary_risk_model`。另修 `make_figures.py:75` 的 E501（标题行 104 字符）。

## 结论

静态审查未发现泄漏红线或结构性问题；本地执行门已通过（见上节），CI 首跑待验证，G6 暂不签。

## 残余风险

- 模型读数与图 35.2 来自主编本机（seed 2035）；换机器/换版本可能小幅变化，正文已标明复跑命令；
- 本轮新增 T1 预测截非负与 7 个测试（无效价 1 + 选型 6）；线性 MAE 已本地更新为 26.955（RMSE 36.220 / P95 75.644），pytest 本地 40 passed / 3 skipped；CI 首跑另记；
- `scikit-learn` 与 `pandas 3.1.2` 的组合已在本机验证可用；
- 中文字体在 matplotlib 中可能回退；若图 35.2 出现方框，需在 `make_figures.py`
  指定本机可用字体或改用英文标签；
- `.github/workflows/ch35.yml` 已添加，首次 push/PR 运行结果待看；
- 类型检查沿用第 34 章豁免口径，待主编确认。
