# A11 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“未运行/待调度方实跑”；离线检查不是平台真实日志、模型评测或真实标注结果。

## 1. 意图

在 A10 成本与延迟的账之后，用离线 CPU-only 的 Python 标准库教学代码接上请求日志到训练集的管道：A10 构造用量日志只读派生视图、契约角色映射与 `skip` 语义、公共包三类数据测试与注入故障、构造双标表与 kappa、数据卡与复现清单；全部夹具为构造示例，不接真实日志平台或标注平台。

## 2. 改动摘要

- 新增 `book/common/data-pipeline/wrapper-a.qmd`：YAML `crossref`、H1 `# 数据管道与标注`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（A5 日志字段 + A10 用量/缓存/回退构造记录、契约 → 许可/PII → 清洗去重切分 → 数据测试 → 标注/仲裁 → 数据卡/复现）、收束句、共享标记与章末练习/验收/自检/用时；不新增图，共享段留空由组装脚本填充。
- 新增 `book/track-a/11-data-pipeline-annotation.qmd`：按 `build_track_common.py` 的拼装规则由 wrapper-a + `body.qmd` 生成（共享段与 `body.qmd` 一致；未手改共享段；`modules.json` 的 `pending` 由调度方改）。
- 新增 `code/shiguang/track-a/a11/`：`view.py`（只读 A10 `usage_log.json`、不改源、不落盘）、`contract.json`（`id_col=request_id`、`group_col=tenant`，其余角色 `null`）、`run_checks.py`（派生视图与构造夹具两类报告，退出码 0/1/2）、`practice.py`（4 个 TODO）、`fixtures/`（`fixture_request_log.csv`、`fixture_request_log_contract.json`、`constructed_double_label.csv`，均标“构造示例/测试夹具，不是数据集”）、`tests/test_a11.py`、`tests/test_practice.py`、`README.md`、`DATA_CARD.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 更新 `book/track-a/_quarto.yml` 的 `chapters` 加入 `11-data-pipeline-annotation.qmd`；更新 `.github/workflows/track-a.yml` 依赖安装行与 `for d in ... a11` 离线循环（按 A10 先例，仅供本地 render 与软件门；不改 `_quarto-publish.yml`、`index.qmd`、主 `book/_quarto.yml`、`published.txt`，不发布）。

- 第 1 轮修改：`body.qmd` 4 处“见 C1 章”改为中性表述（“由文本语料示例另行说明”），`body.qmd` 的 `fixture_double_label.csv` 改为通用“公共包与各册练习里的双标表”，两处“上一节”改为按标题指代（「时间窗、泄漏与数据测试」/「标注：流程、一致性、一致率与仲裁」）；B1/C1/A11 三册生成章共享段同步（md5 与 `body.qmd` 一致）。wrapper-a 必做 1/3/4/6/8 的层级标签与命令路径对齐（注入修复为 L1；`python -m compileall -q .`、`python scripts/build_track_common.py --check`；公共包命令在 `code/shiguang/common/data-pipeline/` 下用 `..\..\track-a\a11\fixtures\...`，去掉对 `required_cols` 删除会失败的误述，改为加缺失列应转红、删配置返回 `skip` 的对比）；必做 8 改为核对 `RUNS.md` 或自己的笔记而非内部出书记录；§1 与 `contract.json`/夹具契约/`view.py` 补充 A5 `tenant_id`、A10 `tenant`、夹具 `rec_id`/`group_id` 的字段对应；L1/L2 层级、必做标签与验收统一为“注入修复归 L1”。
- 第 2 轮修改：该轮对 `body.qmd` 的修改未在磁盘落盘（复核时仍为 4 处「见 C1 章」、1 处 `fixture_double_label.csv`、2 处「上一节」），本轮记录已按实际改写；wrapper-a 必做 4 已改为两步：先从原始夹具 `clean-dedup-split` 到 `<临时目录1>`，再把 `all_clean.csv` 复制到 `<临时目录2>` 造故障（跨 split 复制换新 `rec_id`、同组跨 train/val、改 `ts`、加 `label_echo` 填 `label` 值），只重跑 `check`，不重跑 `clean-dedup-split`。
- 第 3 轮修改：该轮对 `body.qmd`/生成章的修改在复核时未见于磁盘（仍为 4 处「见 C1 章」、1 处 `fixture_double_label.csv`、2 处「上一节」）；本轮记录不沿用第 3 轮的完成表述。
- 第 4 轮修改：该轮把 `body.qmd:92/147/179/190` 改为中性表述并同步三册，但 `body.qmd:104`（双标表句）与 `:126`（「上一节」）在轮末复核时仍为旧文（A11 `:140/:162`、B1 `:142/:164`、C1 `:141/:163` 同）——该轮记录原写「均为 0」与磁盘不符。
- 第 5 轮修改（本轮写入后即刻 `grep`/`md5sum` 复核）：`book/common/data-pipeline/body.qmd:104` 与 `:126` 改完——`fixtures/fixture_double_label.csv` 单句改为同时点明公共包 `fixtures/fixture_double_label.csv`（10 行）与各册练习 `constructed_double_label.csv`（16 行）都只是构造示例、行数字段不同不要混用；`没有它们，上一节的测试报告就没有落点。` 改为 `没有它们，「时间窗、泄漏与数据测试」一节的数据测试报告就没有落点。` 同步 A11 `:140/:162`、B1 `:142/:164`、C1 `:141/:163`。当前复核：`grep -c "见 C1 章"` 与 `grep -c "上一节"` 在 body、A11、B1、C1 均为 0；四者共享段 LF 归一后 md5 一致 `e50985c6…`。wrapper-a 必做 4 的两条命令带 `--contract ..\..\track-a\a11\fixtures\fixture_request_log_contract.json`。

## 3. 我跑了什么

- 作者环境**未执行命令**（无执行权限）：`python view.py`、`python run_checks.py`、`run_checks.py --fixture`、`python -m pytest -q`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`、`python scripts/build_track_common.py --check`、`python scripts/check_merged_numbering.py`、`quarto render book/track-a`、`scripts/count_cjk.py` **均未运行，待调度方实跑**；`RUNS.md` 未预填读数。
- 静态核对（第 5 轮复核）：wrapper 共享标记恰好一对、中间只有空行；wrapper 无内部案例编号/方向名/裸章号/手写图表号/方向内别册 ID；`grep -c "见 C1 章"` 与 `grep -c "上一节"` 在 `body.qmd`、A11、B1、C1 均为 0；四者共享段经 CRLF 归一后 md5 一致（`e50985c6…`）；生成章正文（去代码块）约 8,758 CJK，去章首（492）后约 8,266（以 `count_cjk.py` 实跑为准）；未新增 SVG、未建 `book/track-a/assets/images/a11/`。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 派生只读 | `view.py` 只 `read_text` A10 `usage_log.json`；不写任何数据文件；`read` 后不修改源文件；缺文件/缺字段给出明确错误 |
| 派生视图 `skip` 语义 | 契约 `time_col`/`text_col`/`label_col`/`split_col` 为 `null` → `leakage` 报 `skip` 并在 `skipped` 写 `split_col`；`schema`/`distribution` 有 `pass`，聚合为 `pass` |
| 构造夹具 | `fixture_request_log.csv` 14 行、`FX` 前缀、含 `unknown` 许可、`[手机号]` 占位符、空文本、重复与近重复；`fixture_request_log_contract.json` 显式给 `split.seed=7`、`by=time`、`ratios`；文件头、README、数据卡、正文四处标“构造示例/测试夹具，不是数据集” |
| 注入故障 | `tests/test_a11.py` 覆盖跨 split 精确重复、分组重叠、时间倒挂、禁止特征四类注入均 `fail` |
| 双标与 kappa | `constructed_double_label.csv` 16 行（10 对合、4 对拒、2 对不一致），`raw_agreement=0.875`、`kappa≈0.7090909`；标注员甲/乙，无 `A1/A2` 字样 |
| 报告与判费 | `run_checks.py` 报告只含 `source`/`contract`/三类状态/`reasons`/`skipped`（夹具报告另含 `ledger` 摘要）；退出码 0/1/2 与公共包一致 |
| 边界 | 不改 `modules.json`；不改 A1–A10；不引用 `p4/data.py`；不加案例圣经条目；不写真实 PII/密钥/大文件；共享段只随 `body.qmd` 由公共源同步，未手改共享段内容 |

## 5. 发现与残余风险

- 本轮改动后命令**均未复跑**，存在残余风险：`ruff format` 可能需按实跑输出微调换行；`run_checks.py --fixture` 的 `ledger.final` 具体值以实跑为准（测试只断言不变量，不断言硬编码 `final`，仅断言 `raw == 14` 与恒等式）；`count_cjk.py` 实测值可能略高于静态估算，若超 8,300 需再压 wrapper 章末（不改 `body.qmd`）。
- `book/track-a/11-data-pipeline-annotation.qmd` 由作者按 `build_track_common.py` 的组装规则手工拼装（环境无法执行脚本）；需调度方把 `modules.json` 的 `data-pipeline.targets.a.pending` 改为 `false` 后跑 `python scripts/build_track_common.py` 重生成并 `--check` 确认 0 diff（不一致以脚本重生成结果为准）。
- 真实日志平台、真实标注平台、Spark/分布式：只给地图，未运行、未验证。

## 6. 结论

改动口径已在 wrapper、生成章、a11 代码、夹具、测试与文档中对齐；作者环境未执行命令，待调度方实跑并按实际回填 `RUNS.md`；在实跑通过前，不宣称“已通过工程门”。
