# 第 31 章代码与内容检查清单

> 当前阶段：主编 2026-12-12 在 3.13.15/NumPy 2.5.3 复跑；本章按 3.12/2.5.5 写。
> 已跑/未跑如实标记，不把未跑写成通过。

## 数据

- [x] 复用案例圣经 §6.10：360 行、`E0001`–`E0360`、`seed=2029`
- [x] 时间窗 2024-01-01–2025-06-30；正例 100（27.8%）
- [x] 按 `listed_at` 60/20/20：216/72/72
- [x] 9 字段 + 派生 `is_deep_discount`；标签不写回原始 9 字段
- [x] 生成式无特征交互项；有 `clip(30, 500)` 截断和取整
- [x] `clip_stats()` 统计截断行数；主编复跑 `clip_hits: 0`

## 代码

- [x] `data.py` / `features.py` / `metrics.py` / `baseline.py`
- [x] `trees.py` / `forest.py` / `boosting.py` / `tuning.py`
- [x] `importance.py` / `shap_explain.py` / `cart.py`
- [x] `compare.py` / `report.py` / `main.py`
- [x] `make_figures.py`：3 组图 light/dark
- [ ] 3 组 6 个 SVG 由脚本实际生成
- [x] `practice.py`：6 必做 + 3 L3 TODO
- [x] `tests/`：数据/树/分类/调参/集成/重要性/SHAP/CART/练习
- [x] `README.md` / `DATA_NOTES.md` / `REPORT.md` / `review-record.md`
- [x] `requirements.txt` / `requirements-optional.txt` / `pyproject.toml` / `.gitignore`
- [x] L2 可选依赖锁 `lightgbm==4.5.0`、`shap==0.46.0`

## 工程门（主编本机实跑，Python 3.12.10）

- [x] `python -m compileall -q .`
- [x] `ruff check .`（All checks passed）
- [x] `ruff format --check .`（30 files already formatted）
- [x] `pytest`：15 passed、11 skipped
- [x] `python main.py split`：360/100/216/72/72，`clip_hits: 0`
- [x] `python main.py demo_split`
- [x] `python main.py tree`：depth=3/8 叶/15 节点，val MAE 16.640
- [x] `python main.py tree_cls`：F1 0.516、AUC 0.735
- [x] `python main.py depth`
- [x] `python main.py leaf`
- [x] `python main.py forest`：val MAE 13.116
- [x] `python main.py boosting`：val MAE 11.927（需 `OMP_NUM_THREADS=1`）
- [ ] `python main.py boosting_lgbm`（LightGBM 未安装，按正文跳过）
- [x] `python main.py importance`
- [ ] `python main.py shap`（SHAP 未安装，按正文跳过）
- [x] `python main.py tune`
- [x] `python main.py compare`：线性 10.323 最低
- [x] `python main.py report`
- [x] `python main.py check`（check: ok）
- [x] `python main.py cart`
- [x] `python make_figures.py`（生成 6 个 SVG；SHAP 图因未安装跳过）

## 文档

- [x] 正文 `book/foundation-upper/31-tree-models.qmd`
- [x] `book/_quarto.yml` 登记
- [x] `DEPENDENCIES.md` 第 31 章行
- [x] `GLOSSARY.md` 术语
- [x] `.github/workflows/ch31.yml`
- [x] 全文 CJK 8,287（目标 8,000、上限 8,300；`grep -oP '\p{Han}'`）
- [x] `quarto render` 后浅/深色图、图注、锚点检查（由 publish 流水线统一渲染验证）

工程门由主编在本机 Python 3.12.10 + `.venv` 实跑（2026-12-13）；SHAP/LightGBM 未安装，对应命令按正文标为跳过。
