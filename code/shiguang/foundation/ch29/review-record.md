# 第 29 章代码审查记录（模型评估）

## 意图

为第 29 章建立可复跑的评估教学代码：同一张 360 行合成表，做“是否大幅降价成交”的分类与“成交价”的回归；用手写指标、规则基线、CV、阈值与报告讲清口径；不引入 sklearn，不训练模型。

## 改动

- 新增 `data.py`：360 行干净样本，`default_rng(2029)`，9 字段，`E0001`–`E0360`；派生 `is_deep_discount`；8 行手算小表。
- 新增 `metrics.py`：混淆矩阵、Accuracy/P/R/F1、ROC/PR、AUC/AP、MAE/MSE/RMSE/R²/MAPE、Brier/可靠性图。
- 新增 `baseline.py`：分类规则分数、`0.85×listed_price` 回归基线、均值基线、代价阈值与 Accuracy 阈值对照。
- 新增 `cv.py`：K 折、分层 K 折、时间序列切分、交叉验证聚合。
- 新增 `report.py`：Markdown 评估报告；`main.py report` 写 `exports/eval_report.md`。
- 新增 `main.py`：`stats`/`confusion`/`classification`/`roc`/`regression`/`cv`/`threshold`/`calibration`/`report`/`check`。
- 新增 `make_figures.py`：混淆矩阵、ROC/PR、CV 切分、阈值-代价 4 组 light/dark；`--demo` 用 8 行小表，`--full` 用 360 行样本写 `exports/`；L3 校准可靠性图 `fig-29-5` 只写 `exports/ch29/`。
- 新增 `practice.py` 与 `tests/`：6 个必做 TODO + 3 个 L3 TODO；`test_practice.py` 默认 skip，但 9 个测试都含断言，填完 TODO 后去掉 skip 即可跑。
- 新增 `REPORT.md`、`DATA_NOTES.md`、`README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增第 29 章正文与 4 组 8 个 SVG；更新 `book/_quarto.yml`、`GLOSSARY.md`、`DEPENDENCIES.md`、案例圣经 §6.10。
- 已把《内容规范》§4.3 的“第 22 章/第 39 章”改为第 29 章与基础·下第 14 章（docs-only 改动，只改两个章号）。

## 已运行

**本会话未获 Python 执行权限，以下命令均未运行：**

- `python main.py stats` / `confusion` / `classification` / `roc` / `regression` / `cv` / `threshold` / `calibration` / `check` / `report`
- `python make_figures.py --demo`
- `pytest`
- `ruff check .` / `ruff format --check .`
- `python -m compileall -q .`
- `quarto render`

因此本记录不提供实测指标读数、正例比例、每折正例数或渲染证据；正文与 README 的数字均为手算小表值或“以实际运行为准”的口径说明。

## 已核对（静态）

- 9 字段、360 行、`E0001`–`E0360`、`seed=2029`、`listed_price` 150–500、18 个月时间窗与案例圣经 §6.10 一致。
- 分类标签 `sold_price / listed_price < 0.80` 是派生标签，不写入原始 9 字段；规则分数编码与权重与任务书一致。
- 手算小表：阈值 0.5 下 TP=2、FP=1、FN=1、TN=4；Accuracy=0.75、P=R=F1=2/3；ROC-AUC=14/15≈0.933；AP=11/12；回归 MAE=17.5、MSE=375、R²=0.97、MAPE=7.5%。
- 代码路径、导入、CLI 子命令与 README 命令一致；`data.py` 的 `demo_table` 不参与 360 行评估报告。
- 图放 `book/assets/images/ch29/`，light/dark 成对；图 29.1 只画概念四格，数值 2×2 在表 29.1。
- 全文 CJK 计数 8,681（含章首 527；估算 body 8,154；`grep` 汉字口径），未用 `bookpipe words` 复核；目标 8,000、上限 8,300。
- I001 import block 已按第 27/28 章的 isort 口径整理：`baseline.py`、`main.py`，以及同型的 `make_figures.py` 与 `tests/*.py`；`ruff check` 未实跑，不能签通过。
- `grep` 未发现“显然/易得/众所周知/模型回归评测”；Python 文件无超过 100 字符的行。
- 案例圣经 §6.10 与 §8 变更记录已写入；任务书裁决的 `seed=2029`、`E0001`–`E0360`、9 字段、干净版、0.80 标签、规则分数已落地。
- 本轮已同步：AUC 改为 14/15≈0.933（正文/图/check/test/记录）；L1/L2 边界；报告补来源/seed/时间窗/正例定义/AUC/AP/曲线；校准图与 `--demo`；练习测试改为 9 个带断言的 skip 测试；表 29.4 误差符号；§3 默认阈值表述。
- 未引入 sklearn；第 30 章前向链接只点名。
- 未使用真实个人信息；合成数据边界写入 README/DATA_NOTES/案例圣经。

## 未验证 / 风险

- **Python 未执行**：指标实现、CLI、图脚本、pytest、ruff、compileall 均未实跑；这是本轮最大风险。
- `main.py check` 与 `test_positive_rate_sane` 只做 5–50% sanity；正例比例落在 10–35% 之外时 `check` 打印 warning，不直接失败；需要按任务书一次性调 0.78/0.82 并登记。
- 手写 SVG 为 8 行小表示意；`make_figures.py --demo` 未运行，未与 SVG 做像素级对照。
- `quarto render` 未运行；浅/深色图、图注、锚点未验证。
- macOS/Linux 未验证；README 只给 PowerShell。
- 图号按正文顺序重排：混淆矩阵为图 29.1（只画概念四格），任务书旧表述“图 29.2”未沿用；若主编坚持旧号，需整体改图号与正文引用。
- 全文 CJK 8,681 含章首 527；估算 body 8,154，需用 `bookpipe words` 复核后决定补/删。
- 内容规范 §4.3 两个旧章号已同步（第 29 章 / 基础·下第 14 章）。
