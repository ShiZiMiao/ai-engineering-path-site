# 第 33 章代码审查记录（AI 伦理、隐私与安全基础）

## 意图

在 P1 立项前补一层“风险地图 + 最小审计”：用一份合成复核决策表练习分组
公平性审计、阈值扫描与代理变量检查，并把结果落到 1 页风险清单。数据与
分组按案例圣经 §6.13；不新增平台事实，不做真实审核/风控/处置。

## 改动

- 新增 `code/shiguang/foundation/ch33/`：
  - `data.py`：600 行生成器、甲乙 360/240、基率 20%/35%；
  - `split.py`：固定 60/20/20 切分；
  - `checks.py`：数据不变量与三条 check 断言；
  - `metrics.py`：选择率/TPR/FPR/PPV/准确率、Wilson 区间、分组表；
  - `audit.py`：逻辑回归打分、阈值扫描、代理变量对照；
  - `main.py`：`data`/`fairness`/`threshold`/`proxy`/`check`；
  - `practice.py`、`tests/`；
  - `make_figures.py`：图 33.1 的 light/dark SVG；
  - `RISK_CHECKLIST.md`、`AUDIT_TEMPLATE.md`、`README.md`、`CHECKLIST.md`；
  - `requirements.txt`、`pyproject.toml`、`.gitignore`、`LICENSE`（MIT）。

## 数据事实（按任务书/案例圣经 §6.13）

- 600 行、`R0001`–`R0600`、`seed=2033`；
- `seller_group` 甲/乙 = 360/240；基率 72/360=20%、84/240=35%；
- 7 列：`case_id`、`seller_group`、`desc_score`、`price_gap`、`title_len`、
  `seller_tenure_days`、`needs_review`；模型特征只取中间 4 列；
- `seller_tenure_days` 是教学代理字段，与分组有可测关联；
- `needs_review` 是教学标签，不是平台审核结论/规则；
- 固定 60/20/20：train 360、val 120、test 120；`split_seed=2034`；
- 不用于 P1；无 PII；不与订单表关联。

## 已运行

主编在本机 Python 3.12 + `.venv`（numpy 2.5.5 / pandas 3.1.2 / matplotlib 3.11.2 /
scikit-learn 1.10.0 / pytest 9.2.0）实跑，以下为实际结果：

- `python -m pytest` → **12 passed, 3 skipped**（1.62 s）
- `python main.py check` → `model_metric_gap: 0.842`、`test_n: 120`、`check: ok`
- `python main.py fairness` → `threshold 0.50`；`overall n=120 sel=0.225 tpr=0.485 fpr=0.126 ppv=0.593 acc=0.767`；甲 72 人 `sel=0.014 tpr=0.000 fpr=0.017`，乙 48 人 `sel=0.542 tpr=0.842 fpr=0.345`；counts 甲 0/1/57/14、乙 16/10/19/3（已回填正文 §2）
- `python main.py data` / `threshold` / `proxy` → 均正常输出（阈值扫描 0.3–0.7、代理对照 with/without group 两组读数）
- `python make_figures.py` → 生成 `fig-33-1-measured-{light,dark}.svg`，正文已改用实测图
- `ruff check .` → All checks passed；`ruff format --check .` → 17 files already formatted
- `python -m compileall -q .` → 通过

复跑命令与环境写在 `CHECKLIST.md`；`proxy` 的 0.528/0.842/0.328 与 0.423/0.646/0.242 仍来自试读复跑（非本代理），已写入正文 §2。

## 未验证 / 风险

- `LogisticRegression(max_iter=2000, solver="lbfgs")` 与
  `predict_proba` 按写作时常见接口写；未做 3.12 import smoke test。
- `check` 在固定 test 上跑实际审计模型，断言基率、代理关联与分组指标差异；
  已实跑通过（`check: ok`）。
- 图 33.1 已改为 `make_figures.py` 生成的实测图（`fig-33-1-measured-*.svg`），
  正文图注、读图说明与 `fig-alt` 已同步更新。
- 已跑 `quarto render foundation-upper/33-ai-ethics-privacy-security.qmd`：输出
  `book/_book/foundation-upper/33-ai-ethics-privacy-security.html`，图 33.1 的 `src` 指向
  `../assets/images/ch33/fig-33-1-measured-{light,dark}.svg`，渲染时已复制进 `_book`。
- Mermaid 图 33.2 的 857px 视觉未逐像素核。
