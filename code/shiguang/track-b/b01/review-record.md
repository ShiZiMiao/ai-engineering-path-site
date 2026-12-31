# B1 review record

- 日期：2026-12-23
- 范围：`book/common/data-pipeline/wrapper-b.qmd`（B1 wrapper）；`code/shiguang/track-b/b01/`（`view.py`、`contract.json`、`run_checks.py`、`practice.py`、`tests/`、`fixtures/`、`README.md`、`DATA_CARD.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）
- 依赖：Python 3.12；B1 运行依赖 numpy、pandas（已列入 `requirements.txt`，版本与基础册第 32 章一致）；开发依赖 pytest、ruff（版本与基础册第 32 章及公共模块对齐）
- 数据边界：只读 §6.12 派生视图（来源 §6.12，不改源，教学运行产物）；§6.3 仅作对比佐证与单表清洗对照，不 join、不对账；`fixtures/constructed_double_label.csv` 是构造示例/测试夹具，不是数据集；不新增字段/ID/seed/切分/标签；不发布为数据集
- AI 生成说明：正文 wrapper 与代码由 AI 代理起草，按人工审阅记录复核；未验证项如实列在下方

## 改动摘要

- 新增 `book/common/data-pipeline/wrapper-b.qmd`：YAML `crossref`、H1 `# 数据管道与标注`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（§6.12 90 天窗口、无日期列、不与 §6.3 关联）、固定收束句、共享标记，以及章末练习/验收/自检/用时/下一章问题。不新增图，body 共享段留空由组装脚本填充。
- 新增 `code/shiguang/track-b/b01/`：只读派生视图、`contract.json`、`run_checks.py`、`practice.py`、加载/检查测试、构造双标表、数据卡/运行记录/清单/审查记录。

## 复核项

| 项 | 状态 | 说明 |
|---|---|---|
| wrapper 共享标记唯一且中间只有空行 | 已验证（静态） | 文件内恰好一对 `BEGIN/END`；中间空行 |
| §1 无禁用词（昨天/趋势/环比/转化下降/埋点/事件流/曝光点击） | 已验证（静态检索） | 仅固定否定句“不做时间趋势”；用“无日期列” |
| §1 无 §6.12/§6.3 join/对账/补日期列结论 | 已验证（静态检索） | 只写对比佐证与不关联 |
| `view.py` 只读调用 ch32 生成器、不落盘 | 已验证（上一轮调度方复跑） | 路径 `parents[4]` 指向仓库根；缺路径抛 `FileNotFoundError`；缺依赖给可读错误 |
| `run_checks.py` 调公共模块 `checks.run_checks` | 已验证（上一轮调度方复跑） | 公共模块路径 `BASE.parents[1]/common/data-pipeline`；报告只含 `status`/`reasons`/`skipped` |
| 契约角色为 null 产生 `skip` | 已验证（上一轮调度方复跑） | `leakage` 为 `skip` 且原因含 `split_col` |
| 构造双标表 16 行、甲/乙、不是数据集 | 已验证（上一轮调度方复跑） | 文件头与 `fixtures/README.md` 均标注 |
| 未与 §6.3 join/合并 | 已验证（上一轮调度方复跑） | 只提供 `load_orders_readonly()` 做单表清洗对照，测试断言列名不互通 |

## 本轮修改（第 1 轮审核）

- 共享正文 `book/common/data-pipeline/body.qmd` 与生成章 `book/track-b/01-data-pipeline-annotation.qmd`、`book/track-c/01-data-pipeline-annotation.qmd` 已同步：台账恒等式、许可过滤来源级/行级写法、gold 首次定义、kappa 回链基础册第 50 章、L3 三个判断维度、公共源内部术语（公共源/公共核心/案例圣经等改为读者口径）。
- `wrapper-b.qmd` / `wrapper-c.qmd` 同步：章首去掉 wrapper/公共核心/概念预算内部口径；练习 3 改为可照着做的临时副本注入；练习 2 给出时间戳夹具完整命令；练习 4/5/6 与自检 5/6 改为读者可执行口径（不再出现 `§6.24`、`§6.37`、`验收 gold`、`published.txt`）。
- `code/shiguang/track-b/b01/`：`requirements.txt` 补 `numpy==2.5.5`、`pandas==2.3.3`，`pytest`/`ruff` 与基础册第 32 章对齐（公共模块 `requirements.txt` 同步为 `pytest==9.0.3`/`ruff==0.14.0`）；`view.py` 缺依赖给可读提示；`tests/test_practice.py` TODO 2 改用两类标签、断言 raw agreement 与 kappa 有定义；`DATA_CARD.md` 补缺失/重复 0、实际 commit `8e11f19` 与 config；`README.md` 更新安装说明与 kappa 命令；`CHECKLIST.md`/`RUNS.md` 标注待调度方实跑。
- `book/track-b/index.qmd`、`GLOSSARY.md`：读者口径改写与本轮术语同步（数据管道/数据契约/数据测试/计数台账/数据版本/切片清单/时间窗/分组切分/一致率/锚点样本；许可过滤、金标准条目补 B1/C1）。

## 本轮修改（第 2 轮审核）

- 共享正文 + B1/C1 生成章同步：练习 3 改为先用 `clean-dedup-split` 生成带 `split` 的 `all_clean.csv` 基线再做注入；§5「共享最小代码与测试」删去 `code/shiguang/track-c/c01/` 命令链、`stats.json` 与 `ledger.json` 的区分与切片清单，只留中立说明“文本语料场景…见方向 C 的 C1”，L2 目标与「本章交付」删去切片清单；污染检查限定为文本语料场景的单独检查（公共包 `check` 不含该项）；正文夹具第一处恢复统一标注“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；近重复阈值补注“0.9 是文本语料示例，公共夹具用 3-gram / 0.7”；首处 C-DP 短号补一句解释；章首核心概念改为中文概念名（去掉“不计簇”）。
- `wrapper-b.qmd` 同步：前置补基础册第 47 章，§6.12 标注改为“（基础册第 32 章）只读，不作硬前置；基础册第 50 章（kappa/污染/测试集定义）选读”；练习 3 改为先 `clean-dedup-split` 生成 `all_clean.csv` 基线、确认 check 退出 0 后再注入；练习 4 注明“公式与演算见基础册第 50 章，选读；不读也能用命令得结果”；练习 5 补许可栏写法。
- `wrapper-c.qmd` 与 C1 生成章同步：c01 链说明移到 wrapper-c 的章末块（`p2_readonly.py`、`slice_manifest.py`、`out/stats.json` 与两套计数区分）；核心概念改为中文概念名；L2 验收去掉“C-DP-3 验收落点”。
- `code/shiguang/track-b/b01/`：`DATA_CARD.md` 许可栏改为“数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名”；复现清单改为“本目录尚未纳入版本库，代码 commit 不适用（当前为工作区版本）”；`README.md` 许可栏与 `RUNS.md` 复现清单同步；`GLOSSARY.md` 分组切分笔误“同一天然组”→“同一自然分组”。

## 未验证项

- 本轮 `pytest`/`ruff`/`compileall`/`run_checks.py` 未在作者环境运行（沙箱拦住命令），**待调度方实跑**；`RUNS.md` 已标注上一轮记录与本轮待复跑。
- `build_track_common.py --check`、`check_track_common.py`、`check_merged_numbering.py`：待调度方实跑（本轮由作者同步生成章，需脚本核 0 diff）。
- `quarto render book/track-b` 未运行。
- macOS/Linux 未验证；全章 CJK 字数本轮未用 `scripts/count_cjk.py` 统计（待调度方复核）。
- pandas/numpy 版本按基础册 `requirements.txt`；跨机器版本差异未验证。

## 调度方复跑补记（2026-12-23）

- 已在本机实跑并回填 `RUNS.md`：`run_checks.py` → `schema=pass`、`distribution=pass`、`leakage=skip`；`pytest` 9 passed、4 skipped；`ruff check` 通过（修 `view.py` 数值字符串化与 `tests/test_b01.py` E402 后）、`ruff format --check` 11 files、`compileall` 退出码 0；公共 `kappa --pairs fixtures/constructed_double_label.csv` → `n=16 raw_agreement=0.9375 p_e=0.546875 kappa=0.8620689655172413`。
- 已跑 `build_track_common.py`/`--check`/`check_track_common.py`：组装 `book/track-b/01-data-pipeline-annotation.qmd`，`2 shared chapter(s) up to date`；全章正文 8292 CJK（≤8300；压缩 wrapper 重复说明后），共享 body 6037 未动。
- 仍待：`quarto render book/track-b` 与三册统一站点构建、Mermaid/表目检、macOS/Linux/CI；详见 `RUNS.md`。

## 最终收尾复核（2026-12-23 19:40）

- 第 4 轮主编审核与读者试读均为「通过」；生成章正文 8289 字（≤8300），`build_track_common.py --check` / `check_track_common.py` 通过。
- 调度方最终实跑：`pytest` 9 passed、4 skipped；`run_checks.py` schema=pass、distribution=pass、leakage=skip；`ruff check` 通过；`ruff format --check` 11 files；`compileall` 退出码 0；`quarto render book/track-b` 通过（`_book/index.html` 生成）。
- 写作会话已冻结，不再改公共源；未验证项保留：macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、跨机器 pandas/numpy 版本。
