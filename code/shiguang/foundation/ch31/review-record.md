# 第 31 章代码审查记录（树模型）

## 意图

把第 27–30 章的过拟合、特征、指标与线性基线，接到“分段/交互/非线性”的树模型上：
决策树 → 随机森林 → GBDT/LightGBM → 特征重要性与 SHAP。数据复用案例圣经
§6.10 的 360 行样本，不另造数据；本章接受“树不一定赢线性”的结论。

## 改动

- 新增 `code/shiguang/foundation/ch31/`：
  - `data.py`：360 行生成器、时间切分、6 行分裂小表、二维 XOR 示意；
  - `features.py`：复用第 30 章 9 列特征，不做缩放；
  - `metrics.py` / `baseline.py`：统一指标、价格基线、规则分数、验证集阈值；
  - `trees.py`：回归/分类树、规则导出、深度/叶大小曲线；
  - `forest.py`：随机森林；
  - `boosting.py`：sklearn `HistGradientBoosting` 主线；LightGBM 可选；
  - `importance.py` / `shap_explain.py`：不纯度/置换重要性、TreeExplainer；
  - `cart.py`：L3 CART 分裂与深度 2 小树；
  - `tuning.py`：`TimeSeriesSplit` + Grid/Random 调参；
  - `compare.py` / `report.py` / `main.py`；
  - `make_figures.py`：3 组 light/dark 图；
  - `practice.py`、`tests/`（含分类/调参测试）；
  - `README.md`、`DATA_NOTES.md`、`REPORT.md`、`CHECKLIST.md`、`requirements.txt`、
    `requirements-optional.txt`、`pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-upper/31-tree-models.qmd`。
- 新增 `book/assets/images/ch31/` 下 3 组 6 个 SVG：31.1/31.2 按实测结构/读数重绘，
  31.3 是 SHAP 表结构示意（SHAP 未安装）；`make_figures.py` 可再次生成。
- 更新 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、
  `.github/workflows/ch31.yml`。
- 未改 `code/shiguang/foundation/ch30/`、`docs/case-shiguang.md` 或其他章正文。

## 数据事实

- 复用 §6.10：360 行、`E0001`–`E0360`、`seed=2029`、2024-01-01–2025-06-30、
  正例 100（27.8%）、按 `listed_at` 216/72/72。
- 生成式无特征交互项；有 `clip(30,500)` 截断和取整。主编复跑 `clip_hits: 0`。
- 二维 XOR 示意数据 `seed=31`，只进图 31.1，不进指标/数据卡。
- 第 29 章已用同一 test 做规则基线，第 30 章用于最终模型一次；本章第三次仅作
  教学对照，不是独立验收。正文已披露；未写“P1 重新切分”，只写“不用于 P1
  真实定价”和“严格项目应重新切分留出集”。

## 已运行（主编 2026-12-12，3.13.15/NumPy 2.5.3）

- `split`：360/100/216/72/72，`clip_hits: 0`。
- `demo_split`：Gini 0.500→0.000；方差 2191.667→166.667；阈值 10.5。
- `tree`：depth=3、8 叶、15 节点；val MAE 16.640、RMSE 21.796、R² 0.920；
  8 个叶全按 `listed_price` 切。
- `tree_cls`：F1 0.516、AUC 0.735。
- `depth`：val 38.06、23.14、16.64、17.99、17.02、17.19；不是干净 U 形。
- `leaf`：best leaf=1、val 15.445；leaf=32 时 23.630。
- `forest`：val MAE 13.116；`boosting`：val MAE 11.927（需 `OMP_NUM_THREADS=1`）。
- `compare`：线性 10.323 最低；单树 16.640、森林 13.116、GBDT 11.927。
- `importance`：`listed_price` 0.913/72.014；`usage_months` 0.049/2.402；
  `months_since_start` 0.021/0.000。
- `cart` 与 sklearn 预测一致；`check: ok`；主编复跑 `pytest` 12 通过、10 skip
  （本轮新增分类/调参测试未复跑）。
- `report` 在只读环境未写盘；`shap`/`lightgbm` 未安装，相关命令跳过。
- 正文 CJK 8,287（`grep -oP '\p{Han}' | wc -l`，含章首；目标 8,000、上限
  8,300）；7 个编号节 + 章末块。
- 静态 grep：未发现“显然/易得/众所周知/模型回归评测”。

## 未验证 / 风险

- **Python 版本**：本章按裁决用 3.12（`requires-python >=3.12,<3.13`）；
  第 30 章试读环境是 3.13.15。未回改第 30 章；正文与 `DATA_NOTES.md` 已披露
  “第 30 章读数来自 3.13.15/NumPy 2.5.3，复跑允许末位差异”。
- **依赖**：L1 base 依赖已锁；L2 可选依赖锁 `lightgbm==4.5.0`、`shap==0.46.0`，
  但本机未做安装/import smoke test。
- **读数**：主编复跑值已回填正文、REPORT、DATA_NOTES；test 表因只读环境未生成，
  `REPORT.md` 明确写“未生成”，不用占位数字。
- **图**：图 31.1/31.2 已按主编复跑结构/读数改绘；图 31.3 仍是构造示意（SHAP
  未安装），图注已明确“不是实测值”；`make_figures.py` 未运行。
- **测试集复用**：第三次使用同一 test；严格项目应重新切分留出集。
- **LightGBM/SHAP 平台差异**：Windows 需 VC++ 运行库；SHAP 依赖 numba，
  3.12 轮子可用性需 smoke test 确认。
- **案例圣经**：本章未新增 §6.11/§6.12；复用 §6.10，按裁决不改
  `docs/case-shiguang.md`。

## G1–G8 自检

| 门 | 状态 | 说明 |
|---|---|---|
| G1 结构 | 静态通过 | 7 个编号节 + 章末块；L3 引用改为 §3.1/§5.1/§6.1；`_quarto.yml` 已登记。 |
| G2 代码 | 部分通过 | 主编复跑 split/demo/tree/tree_cls/depth/leaf/forest/boosting/importance/compare/check/cart；新增 tune/分类测试未复跑；report 未写盘；SHAP/LightGBM 跳过。 |
| G3 事实 | 部分通过 | 核心读数按主编复跑回填；过拟合结论已按 15.528/16.640 改写；逻辑回归统一 `C=1e6`；图 31.3 明示示意。 |
| G4 教学 | 部分通过 | 概念簇 3 个；L3 节号修正；L1/L2 命令与必修对齐；L2 调参新增 `tuning.py`，但 `tune` 未复跑；SHAP 改为表输出。 |
| G5 一致 | 静态通过 | 术语、案例字段、9 列特征与第 27–30 章一致；环境差异已披露。 |
| G6 工程 | 部分通过 | 分类/调参测试已补；`pytest` 12 通过/10 skip；`ruff` 本轮修正后未复跑；`compileall`/CI 未跑。 |
| G7 时效/算力 | 通过 | 原理层/工具层已标；CPU/4 GB/无 GPU/无 API key；官方链接已给。 |
| G8 AI 审查 | 部分通过 | 记录已运行/未运行项；未跑项不签通过；测试不硬编码模型读数。 |

## 待复核（复跑后）

1. `py -3.12` 建 venv，安装 base + optional；做 LightGBM/SHAP import smoke test。
2. 跑 `tune` 与新增分类测试；跑 `report` 生成 test 表。
3. 跑 `make_figures.py`，确认 6 个 SVG 与实际图注一致；检查 light/dark。
4. 跑 `ruff check`/`ruff format --check`/`compileall`/`ch31.yml`。
5. 跑 `quarto render`，检查图注、锚点、面包屑与 `_book` 图片路径。
6. 复核正文 CJK 8,000±；若超 8,300，等量删减。
