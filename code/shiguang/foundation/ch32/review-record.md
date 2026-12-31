# 第 32 章代码审查记录（无监督学习）

## 意图

把第 27 章的“没有标签也能找结构”、第 28 章的缩放/异常口径、第 29 章的
“监督指标不适用于聚类”、第 23 章的 SVD 接到一次完整的无监督实践：
KMeans 分群 → k 选择与稳定性 → PCA/SVD 降维 → t-SNE 看图 → 画像 →
距离型异常 + 人工复核。数据用任务书批准的合成买家行为表，不另造平台事实。

## 改动

- 新增 `code/shiguang/foundation/ch32/`：
  - `data.py`：600 行生成器、4 个生成组、12 注入 + 3 正常极端、6 行手算表；
  - `features.py` / `kmeans.py` / `evaluate.py`；
  - `pca.py` / `tsne.py` / `profile.py` / `anomaly.py`；
  - `compare.py` / `report.py` / `main.py`；
  - `make_figures.py`：4 组 light/dark；
  - `practice.py`、`tests/`；
  - `README.md`、`DATA_NOTES.md`、`REPORT.md`、`CHECKLIST.md`、
    `requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-upper/32-unsupervised-learning.qmd`。
- 新增 `book/assets/images/ch32/` 下 4 组 8 个 SVG（手工示意，脚本可复跑）。
- 更新 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、
  `.github/workflows/ch32.yml`。
- 更新 `docs/case-shiguang.md` §6.12、`DATA_NOTES.md` 沉睡组口径、
  `report.py` 子样本 ARI、`tsne.py` `--plot/--subset`、`main.py data` 可见输出；
- 未改 `code/shiguang/foundation/ch31/`、其他章正文、`_quarto-publish.yml`。

## 数据事实（按任务书/数据说明）

- 600 行、`U0001`–`U0600`、`seed=2032`、90 天教学窗口；
- 7 个行为特征；`user_id` 只作索引；
- 4 个生成组 180/120/180/120（30/20/30/20），只是生成装置；
- 12 个注入异常（3 类 × 4）+ 3 个正常极端；覆盖不增行；
- 隐藏标签单独返回；不进特征、不参与拟合/选 k/定阈值；
- `return_rate` 0 单记 0；`category_count` 浏览口径 0–4；
- 沉睡组 `days_since_last_active > 90` 的非注入行，90 天订单/浏览/活跃天均为 0；行为矛盾注入改为 60–89 天；
- 只覆盖买家侧；`orders_90d`/`gmv_90d` 直接生成，不是订单表聚合；
- 不与 §6.3 订单表关联；不用于 P1；无 PII。

## 已运行

- 主编 2026-12-12 在 Python 3.13 下复跑过修改前的主要命令；本代理沙箱未授予执行权限，
  未直接运行 `python`、`pytest`、`ruff`、`compileall`、`quarto render` 或
  `make_figures.py`，也未取得逐条复跑读数。本轮改动（沉睡组一致性、`report` 子样本 ARI、
  `tsne --plot/--subset`、`data` 输出）后尚未复跑，旧读数不能当本轮验证。
- 静态核对：文件清单、章节结构、术语首现、禁用词为人工/字面检查；
  正文 CJK 见 `CHECKLIST.md`；`显然/易得/众所周知/模型回归评测` 静态 grep 无命中。
  这些不算运行验证。

## 未验证 / 风险

- **读数回填**：主编已在 3.13 复跑主要命令，但本代理未取得逐条输出；正文用
  “以命令输出为准”，不预填数字。
- **API**：`KMeans(n_init, random_state)`、`PCA`、`TSNE(init="pca",
  learning_rate="auto")`、`silhouette_score`、`adjusted_rand_score`、
  `IsolationForest(contamination)`、`np.linalg.svd(full_matrices=False)`
  按写作时常见接口写；未做 3.12 的 import smoke test。
- **图**：4 组 SVG 是手工示意，未由 `make_figures.py` 生成；图注已标“示意/
  以复跑为准”，不能当实测图。
- **案例圣经**：§6.12 已登记；字段/范围/seed/12+3 与 `DATA_NOTES.md` 一致。
- **测试**：`tests/` 已写；主编 3.13 复跑主要命令，3.12/CI 未复跑；
  `practice.py` 测试默认 skip。
- **t-SNE**：600 行在普通 CPU 上通常可接受；`--subset 300` 降级已写入 CLI。
- **Windows/CI**：未在 Windows 3.12 或 GitHub Actions 复跑；CI 文件按第 31 章
  模板写，未触发。

## G1–G8 自检

| 门 | 结果 | 说明 |
|---|---|---|
| G1 结构 | 通过（静态） | 章号/前置/8 节/跨章引用已写；案例圣经 §6.12 已登记；`_quarto.yml` 已加，render 未验证 |
| G2 代码 | **部分验证** | 主编 3.13 复跑过修改前版本；本轮改动未复跑，3.12/CI 未验证 |
| G3 事实 | **未验证** | API 名称按常见接口写；未逐条对照官方文档；数据事实来自案例圣经 §6.12 |
| G4 教学 | 通过（静态） | 3 个概念簇；L1→L2→L3；L3 标 🔴 可跳过；未发现“显然/易得/众所周知” |
| G5 一致 | 通过（静态） | 术语、字段、代码命名与 §6.12 对齐；GLOSSARY 已补 PCA/肘部法/k-means++ |
| G6 工程 | 部分 | README/DATA_NOTES/REPORT/CHECKLIST/review record/CI/requirements 已写；3.13 复跑，3.12/CI 未跑 |
| G7 时效/算力 | 通过（静态） | 原理层/工具层已分；官方链接已补；CPU/4 GB/无 GPU 与 `--subset` 降级已写 |
| G8 AI 审查 | 本记录 | 未把未跑写成通过；未编造读数；图的示意属性已披露 |

## 待确认问题

1. 主编 3.13 复跑的具体读数是否回填正文/REPORT；当前正文不预填。
2. 4 组 SVG 是否等 `make_figures.py` 实跑后替换；当前是手工示意。
3. 实测选定 k 若不是 4，§6 的画像示例与练习命令需同步改为选定 k。
4. `IsolationForest`/`TSNE` 的 3.12 兼容性需一次 import smoke test；不兼容时只改工具调用，不改教学结构。
