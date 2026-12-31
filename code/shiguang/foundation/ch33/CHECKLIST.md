# 第 33 章代码与内容检查清单

> 本章工程门由主编在本机 Python 3.12 + `.venv` 实跑通过（版本见
> `requirements.txt`）；运行项 `[x]` 表示已执行并记录结果，静态项 `[x]`
> 表示文件已写/已核对字面。未闭合项单列在「已知未验证」。

## 数据

- [x] `data.py`：600 行、`R0001`–`R0600`、`seed=2033`
- [x] `seller_group` 甲/乙 = 360/240；基率 72/360=20%、84/240=35%
- [x] 7 列：`case_id`/`seller_group`/`desc_score`/`price_gap`/`title_len`/`seller_tenure_days`/`needs_review`
- [x] `seller_tenure_days` 为教学代理字段，与分组有可测关联
- [x] `needs_review` 为教学标签，不是平台审核结论/规则
- [x] 固定 60/20/20：train 360、val 120、test 120；`split_seed=2034`
- [x] 不用于 P1；无 PII；不与订单表关联

## 代码

- [x] `data.py` / `split.py` / `checks.py` / `metrics.py` / `audit.py` / `main.py`
- [x] `practice.py`：3 个必做 TODO
- [x] `tests/`：数据/指标/审计/练习
- [x] `make_figures.py`：图 33.1 light/dark
- [x] `RISK_CHECKLIST.md` / `AUDIT_TEMPLATE.md` / `README.md` / `review-record.md`
- [x] `requirements.txt` / `pyproject.toml` / `.gitignore` / `LICENSE`（MIT）

## 工程门（主编在本机 Python 3.12 + .venv 实跑，2026-12-12）

- [x] `python -m compileall -q .` → 通过
- [x] `ruff check .` → All checks passed
- [x] `ruff format --check .` → 17 files already formatted
- [x] `pytest` → 12 passed, 3 skipped
- [x] `python main.py data` → 正常
- [x] `python main.py fairness` → threshold 0.50 / overall n=120 / 甲 72 / 乙 48
- [x] `python main.py threshold` → 0.3–0.7 扫描正常
- [x] `python main.py proxy` → with/without group 两组读数
- [x] `python main.py check` → check: ok（model_metric_gap 0.842）
- [x] `python make_figures.py` → 生成 fig-33-1-measured-{light,dark}.svg

## 文档

- [x] 正文 `book/foundation-upper/33-ai-ethics-privacy-security.qmd`
- [x] `book/_quarto.yml` 登记
- [x] `DEPENDENCIES.md` 第 33 章行
- [x] `GLOSSARY.md` 新术语
- [x] 案例圣经 §6.13/§8
- [x] `.github/workflows/ch33.yml`
- [x] 全文 CJK 8,300（目标 8,000、上限 8,300）
- [x] `quarto render` 后浅/深色图、Mermaid、图注、锚点检查
  → 已渲染 `book/_book/foundation-upper/33-ai-ethics-privacy-security.html`；
  图 33.1 的 `src` 指向 `../assets/images/ch33/fig-33-1-measured-{light,dark}.svg`，
  文件已随渲染复制进 `_book/assets/images/ch33/`；Mermaid 33.2 的 857px 视觉未逐像素核。

## 已知未验证

- `LogisticRegression`、`predict_proba`、手写均值/标准差标准化与
  `pd.DataFrame.sample` 的 API 未做 3.12 import smoke test（其余命令已实跑）。
- Mermaid 图 33.2 未做 857px 视觉检查。
