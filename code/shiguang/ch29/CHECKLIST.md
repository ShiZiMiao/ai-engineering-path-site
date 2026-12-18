# 第 29 章代码与评估检查清单

> 当前阶段：主编审核与读者试读已通过（内容层）；代码、正文与图已落盘；本会话未获 Python 执行权限，`pytest`/`ruff`/`compileall`/`quarto render` 均未运行。已跑/未跑如实标记。

## 数据

- [x] 360 行；`E0001`–`E0360`；`seed=2029`；`listed_price` 150–500；18 个月时间窗
- [x] 9 字段与案例圣经 §6.10 一致
- [x] 干净版：无缺失/异常/重复/别名注入
- [x] 分类标签 `sold_price / listed_price < 0.80` 为派生标签，不写入原始 9 字段
- [x] 规则分数与回归基线的编码/权重写死
- [ ] `python main.py stats` 复跑正例数与比例（目标 20–25%，可接受 10–35%）
- [ ] 正例比例若 <10% 或 >35%，一次性调 0.78/0.82 并登记

## 代码

- [x] `data.py`：生成、派生标签、8 行手算小表
- [x] `metrics.py`：混淆矩阵/P/R/F1/ROC/PR/AUC/AP/MAE/MSE/RMSE/R²/MAPE/Brier/可靠性图
- [x] `baseline.py`：规则分数、价格基线、均值基线、代价阈值
- [x] `cv.py`：K 折/分层 K 折/时间序列切分/交叉验证聚合
- [x] `report.py`：Markdown 报告
- [x] `main.py`：`stats`/`confusion`/`classification`/`roc`/`regression`/`cv`/`threshold`/`calibration`/`report`/`check`
- [x] `make_figures.py`：4 组图 light/dark；`--demo`/`--full`
- [x] `practice.py`：6 个必做 TODO + 3 个 L3 TODO
- [x] `tests/`：pytest；`test_practice.py` 默认 skip
- [x] `REPORT.md`、`DATA_NOTES.md`、`README.md`、`review-record.md`
- [x] `requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 4 组 8 个 SVG 已落 `book/assets/images/ch29/`

## 工程门

- [ ] `python -m compileall -q .`
- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `pytest`
- [ ] `python main.py stats`
- [ ] `python main.py confusion`
- [ ] `python main.py classification`
- [ ] `python main.py roc`
- [ ] `python main.py regression`
- [ ] `python main.py cv`
- [ ] `python main.py threshold`
- [ ] `python main.py calibration`
- [ ] `python main.py check`
- [ ] `python main.py report`
- [ ] `python make_figures.py --demo`

## 文档

- [x] 案例圣经 §6.10 与 §8 变更记录
- [x] 正文 `book/foundation-upper/29-model-evaluation.qmd`
- [x] `book/_quarto.yml` 登记
- [x] `GLOSSARY.md` / `DEPENDENCIES.md` 更新
- [x] 全文 CJK 8,681（含章首 527；估算 body 8,154；目标 8,000、上限 8,300）
- [x] 静态 grep：无“显然/易得/众所周知/模型回归评测”；Python 文件无 >100 字符行
- [ ] `quarto render` 后浅/深色图、图注、锚点检查
- [x] 内容规范 §4.3 两个旧章号已同步（第 29 章 / 基础·下第 14 章）

本会话未运行任何 Python 命令；复跑前不签“代码可运行”。
