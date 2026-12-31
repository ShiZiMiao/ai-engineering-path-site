# C1 review record

> 状态：**第 1 轮小修已完成，工程门与复跑待调度方实跑**。作者环境 `python`/`pytest`/`ruff`/`build_track_common.py` 命令被沙箱拦截，未执行；下列“已验证”只覆盖静态对照与人工修改，“已验证（实跑）”只保留上一轮调度方记录。

## 1. 意图

为方向 C 第 1 章（C1）提供 C 册 wrapper、C 册专属只读示例（P2 语料只读派生、切片清单、数据测试、数据卡）。第 1 轮小修修正：命令链 `state` 报告表述、`p2_readonly.py` 输入错误退出码 2、数据卡结论行不把 `ok=true` 写成“全部通过”、c01 README/清单/数据卡去 `§6.15` 与 `P1/P3/P4`、删“与内容规范”、数据卡模板指向本章 §数据卡、清洗输入为许可过滤后的行、基础册第 50 章列为建议补读、注明污染检查仅 Python 调用可触发。

## 2. 交付物

- 正文 wrapper：`book/common/data-pipeline/wrapper-c.qmd`（已改：许可口径/读者口径/两条命令链/练习与验收/自检）。
- 共享 body：`book/common/data-pipeline/body.qmd`（已改：数据流图、许可过滤、台账/两套口径、基础册回链、kappa 压缩、数据卡许可栏、两套命令链、排查表、饱和度、L3 维度、交付物）。
- 生成章：`book/track-c/01-data-pipeline-annotation.qmd`（本轮由 wrapper+body 手工同步；需以 `scripts/build_track_common.py --check` 0 diff 为准）。
- 代码：`code/shiguang/track-c/c01/`（`c1_checks.py` 新增 `near_split_overlap`、`contamination`、顶层 `skipped`、PII 字段级检查；`slice_manifest.py` 新增 `InputError`/退出码 2、数据卡许可口径、`skipped` 输出；`practice.py` 明确输入输出约定；`tests/test_c1.py` 覆盖新检查、`main()` 返回退出码 2（`test_cli_entry_returns_2_on_input_error`）、练习断言；README、RUNS、CHECKLIST、`out/` 示例同步）。
- 术语表：`GLOSSARY.md` 新增数据管道、数据契约、数据测试、计数台账、数据版本、切片清单、时间窗、一致率、锚点样本，并补许可口径边界说明。
- 图片：无（C1 wrapper 不新增 SVG）。

## 3. 已验证 / 未验证

### 已验证（静态）

- `wrapper-c.qmd` / 生成章：H1 `# 数据管道与标注`；恰好一对共享标记；H2 仅 §1 与章末块；§1 末句固定收束；无图片引用；无“显然/易得/众所周知/模型回归评测”；无裸章号（仅“基础册第 N 章”/C0/C1/C2/C8/C9 等前缀 ID）。
- `body.qmd`：`fig-dp-1-pipeline` 含许可过滤与数据测试，标注/仲裁改为有标签分支；`tbl-dp-3-kappa` 被移除（kappa 回链基础册第 50 章），其余 `@fig-dp-1-pipeline`/`@fig-dp-2-window`/`@tbl-dp-2-data-tests`/`@tbl-dp-4-datacard`/`@tbl-dp-5-triage` 引用与定义一一对应。
- 许可口径三处一致：wrapper/body 写行字段 `license` 为 `synthetic-a`/`synthetic-b`（`unknown` 整源排除）、卡片许可栏“数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名”；`slice_manifest.py` 生成文本与 `out/DATA_CARD.md` 同步；`tests/test_c1.py` 断言卡片含“待确认 / 教学示例”与 `synthetic-a`/`synthetic-b`。
- 数据测试：`c1_checks.run_checks` 现含 `near_split_overlap`（字符 5-gram Jaccard≥0.9，跨 split 近重复命中 fail）与 `contamination`（无外部评测集 skip 并写原因；提供 `eval_texts` 命中 fail）；顶层 `skipped` 列出跳过项；`out/checks.json` 已手工同步为 9 项 + skipped。
- 退出码：`slice_manifest.py` 与 `p2_readonly.py` 的 `main()` 均捕获输入/环境错误，打印 `input_error:` 到 stderr 并返回 2；README 与代码一致。
- 数据卡结论行：`slice_manifest.py` 把 `ok=true` 且含 skip 写成“无 fail（含 1 项 skip：contamination）”，不写“全部通过”；`tests/test_c1.py` 断言卡片不含“全部通过”、含新表述与“基础册第 47 章”、不含 `P1/P3/P4`。
- 台账口径：body 写两套口径（剩余条数 vs `*_dropped` 累计掉量），与公共包 `ledger.json` 和 c01 `stats.json` 对应。
- 术语：`GLOSSARY.md` 已登记本章核心术语；`数据测试` 与软件测试/模型评测边界写入术语边界。
- 练习：`practice.py` 3 个 TODO 的输入/输出/空输入约定写入 docstring；`test_practice_assertions` 在未实现时自动 skip、实现后按断言校验；README 不再说“去掉 skip”。

### 已验证（实跑，上一轮，不代表本轮）

- 上一轮调度方实跑 `p2_readonly.py` 计数与基础册第 47 章 P2 语料设计值一致；旧版 7 项 checks 全 pass；`pytest` 3 passed/1 skipped；`ruff`/`format`/`compileall` 通过（见 `RUNS.md` 上轮记录）。

### 未验证（待调度方实跑）

- 本轮 `python p2_readonly.py`、`python slice_manifest.py --out-dir out`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`。
- `python scripts/build_track_common.py --check` 0 diff（本轮生成章为手工同步，必须由脚本核验）；`quarto render book/track-c`。
- 公共包 `--corpus p2` 主路径未实现；macOS/Linux/CI 未验证。

## 4. 待调度方实跑

在 `code/shiguang/track-c/c01/`：

```powershell
python p2_readonly.py
python slice_manifest.py --out-dir out
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

在仓库根：

```powershell
python scripts/build_track_common.py
python scripts/build_track_common.py --check
python scripts/check_track_common.py
python scripts/check_merged_numbering.py
```

若 `build_track_common.py` 组装的生成章与本轮手工同步版本有差异，以脚本结果为准并重跑。

## 5. 调度方最终实跑与收尾（2026-12-23 19:35）

- 已实跑：`p2_readonly.py` 计数与 `RUNS.md` 一致；`slice_manifest.py --out-dir out` 9 项中 8 pass、`contamination=skip`（无外部评测集）；`pytest` 5 passed、1 skipped；`ruff check`、`ruff format --check`（9 files）、`compileall` 通过。
- 已组装并渲染：`scripts/build_track_common.py --check` → `ok: 2 shared chapter(s) up to date`；修复 `book/track-c/theme/track-components.scss` 缺少 `/*-- scss:rules --*/` 层标记后 `quarto render book/track-c` 通过。
- 公共源共享段在第 4 轮复核后做过通用化清理并重新组装，生成章正文 8282 字（≤8300）；第 4 轮主编与读者均通过，流水线收尾完成（写作会话冻结，不再改公共源）。
- 仍未验证：公共包 `--corpus p2` 主路径、macOS/Linux/CI、浏览器深浅图/Mermaid 目检。详见 `RUNS.md`。
