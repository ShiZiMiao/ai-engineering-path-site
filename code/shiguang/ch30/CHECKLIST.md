# 第 30 章代码与内容检查清单

> 当前阶段：试读/主编已代跑 `split/demo/linear/logistic/sklearn/tune/check` 与
> `ruff check`/`format --check`；`pytest`/`compileall`/`report` 实际写盘/
> `make_figures.py`/`quarto render` 仍未跑。已跑/未跑如实标记。

## 数据

- [x] 复用案例圣经 §6.10：360 行、`E0001`–`E0360`、`seed=2029`
- [x] 时间窗 2024-01-01–2025-06-30；正例 100（27.8%）
- [x] 按 `listed_at` 60/20/20：216/72/72
- [x] 9 字段 + 派生 `is_deep_discount`；标签不写回原始 9 字段
- [x] 9 列特征 + 常数列 = 10 列设计矩阵
- [x] 第 29 章 `python main.py check` → `check: ok`（主编代跑）
- [x] ch30 `python main.py split` 与上面读数逐项一致（试读代跑）

## 代码

- [x] `data.py` / `features.py`
- [x] `linear.py` / `logistic.py`
- [x] `sklearn_compare.py` / `tuning.py` / `baseline.py`
- [x] `report.py` / `main.py`
- [x] `make_figures.py`：3 组图 light/dark
- [x] 3 组 6 个 SVG 已落 `book/assets/images/ch30/`
- [x] `practice.py`：6 必做 + 3 L3 TODO
- [x] `tests/`：数据/线性/逻辑/sklearn/调优/基线/报告/练习
- [x] `README.md` / `DATA_NOTES.md` / `REPORT.md` / `review-record.md`
- [x] `requirements.txt` / `pyproject.toml` / `.gitignore`
- [x] `requirements.txt` 已锁 NumPy 2.5.3 / sklearn 1.9.1 / SciPy 1.18.1

## 工程门

- [ ] `python -m compileall -q .`
- [x] `ruff check .`（试读环境）
- [x] `ruff format --check .`（试读环境；主编 0.17.1 抽检点已在 report.py 预计算消除）
- [ ] `pytest`
- [x] `python main.py split`
- [x] `python main.py demo`
- [x] `python main.py linear`
- [ ] `python main.py linear_fail`
- [x] `python main.py logistic`
- [x] `python main.py sklearn`
- [x] `python main.py tune`
- [ ] `python main.py report`（试读报 `KeyError: roc_auc`；已修 `threshold_by_f1`，修复后未重跑，未生成 exports）
- [x] `python main.py check`
- [ ] `python make_figures.py`

## 文档

- [x] 正文 `book/foundation-upper/30-linear-logistic-regression.qmd`
- [x] `book/_quarto.yml` 登记
- [x] `DEPENDENCIES.md` 第 30 章行
- [x] `GLOSSARY.md` 术语
- [x] `.github/workflows/ch30.yml`
- [x] 案例圣经 §6.11 登记文本在 `CASE_BIBLE_6_11.md`，随交付提交（由主编登记，§6.10 不动）
- [x] 全文 CJK 8,300（含章首；目标 8,000、上限 8,300）
- [ ] `quarto render` 后浅/深色图、图注、锚点检查

本会话未直接运行 Python；以上 `[x]` 来自试读/主编代跑。`pytest`、`compileall`、
`report` 实际写盘、`make_figures.py` 与 Quarto/CI 仍未跑；复跑前不把整章签为
“全部验证通过”。
