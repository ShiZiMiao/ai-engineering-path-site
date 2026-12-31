# B2 review record

- 日期：2026-12-23
- 范围：`book/common/evaluation/wrapper-b.qmd`（B2 wrapper）；`book/common/evaluation/body.qmd` 与 `book/common/evaluation/wrapper-c.qmd`（公共源同步修改，仅限各轮列出的条目）；生成章 `book/track-b/02-evaluation-system.qmd`、`book/track-c/02-evaluation-system.qmd`；`code/shiguang/track-b/b02/`（`report_check.py`、`practice.py`、`fixtures/`、`tests/`、`README.md`、`EVAL_PROTOCOL.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`code/shiguang/common/evaluation/`（`metrics.py`、`README.md`、`tests/test_evaluation.py`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`，仅限各轮列出的条目）
- 依赖：Python 3.12；本目录只用标准库（`json`/`argparse`/`pathlib`）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`（与公共模块及 b01 对齐）；CPU-only、离线；无 GPU、无 API key、无 Docker
- 数据边界：`fixtures/` 两份评估报告是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；不新增数据事实/字段/ID/seed/切分/gold；不改任何已登记教学数据；不写平台结论/模型能力结论
- AI 生成说明：正文 wrapper 与代码由 AI 代理起草；未验证项如实列在下方

## 改动摘要

- 新增 `book/common/evaluation/wrapper-b.qmd`：YAML `crossref`、H1 `# 评测体系`、轻量章首 + 折叠“本章怎么读”、§1 通用离线评估工作日场景（只读点名基础册第 29 章合成键盘评估样本，不写行数/字段/读数）、统一收束句、共享标记，以及章末练习/验收/自检/用时/下一章问题。不新增图，body 共享段留空待组装脚本填充。
- 新增 `code/shiguang/track-b/b02/`：评测报告字段核对器 `report_check.py`、两份构造评估报告夹具、`practice.py`（4 个 TODO）、测试、`EVAL_PROTOCOL.md`、README/RUNS/CHECKLIST/review record。

## 复核项

| 项 | 状态 | 说明 |
|---|---|---|
| wrapper 共享标记唯一且中间只有空行 | 已验证（静态） | 文件内恰好一对 `BEGIN/END`；中间空行 |
| H1 为 `# 评测体系`、不写章号 | 已验证（静态） | 符合任务书 |
| 收束句为统一裁决句 | 已验证（静态） | “下面 §2 起是评测的公共核心，指标、评估数据与层级口径以公共源为准。” |
| §1 无内部案例编号/具体读数/字段/ID/seed | 已验证（静态） | 只点名“基础册第 29 章登记的合成键盘评估样本” |
| B2 验收不含 LLM-as-judge/judge/kappa 必做 | 已验证（静态） | 必做与验收只覆盖 C-EV-1/2/3 的 B 侧内容；选做 4 为 L3 只读阅读、不计入验收 |
| 排序指标 L1 只到基本含义与选型 | 已验证（静态） | MAP 未要求计算；截断/位置敏感性在选做 |
| 未新增图片文件 | 已验证（静态） | 未创建 `book/track-b/assets/images/b02/`；wrapper 未引用图片 |
| 构造夹具标注与禁用前缀 | 已验证（静态） | `_note`、`fixtures/README.md`、README 均标“构造示例/测试夹具，不是数据集”；无已登记 ID 前缀 |
| `report_check.py` 不计算指标、不写业务读数 | 已验证（静态） | 只检查字段与禁用术语；输出 `status`/`missing_fields`/`banned_terms`/`warnings`；禁用术语按失败处理 |
| 与公共源边界 | 已验证（静态） | 不重复实现指标/区间/门禁/泄漏检查；公共源与数据管道包均已落地；不修改 `book/common/modules.json`、`body.qmd`、`wrapper-c.qmd` 的其他部分或会话外章节 |

## 第 1 轮修改（2026-12-23）

- `book/common/evaluation/body.qmd`：全文“评估集”统一为“评测集”；“下一章接口”改为通用“从评测到下一环节”，删除与 B3 冲突的部署/冷启动/监控/回滚表述；“生成评测与 LLM-as-judge”节目标改为“共享阅读，不计入本章统一验收；是否纳入本册 L2 以各册练习与验收为准”；补充排序指标英文全称与基本含义并回链基础册第 53 章；§5 目标由“三种泄漏与两种样本偏差”改为“五类数据泄漏与四类样本偏差”，与正文和验收一致。
- `book/common/evaluation/wrapper-b.qmd`：章首前置改为 `B1 + 基础册第 27/28/29 章`，读法把 27/28/29 列为硬前置回链、50/53 为回链、13/15 为工程门回链、56 为选读；全部“评估集”改为“评测集”；必做 1 补排序指标英文全称/定义位置与基础册第 53 章回链；必做 3 改为用 B1 公共数据管道包 `clean-dedup-split` 与 `check`（含 `fixture_timestamp_leak.csv`）做时间/随机切分对照与泄漏演练；L1 验收改为“五类数据泄漏、四类样本偏差”。
- `book/track-b/02-evaluation-system.qmd`、`book/track-c/02-evaluation-system.qmd`：同步上述 body 与 wrapper 修改（因沙箱未能执行 `build_track_common.py`，已在两生成章手工对齐，待调度方复跑 `--check` 确认 0 diff）。
- `code/shiguang/track-b/b02/report_check.py`：`check_report` 增加 `banned_terms`；禁用术语使 `status="fail"`、退出码 1，与文件头和 README 一致；`tests/test_b02.py` 改为 `test_banned_term_fails` 断言失败与 `banned_terms`。
- `code/shiguang/track-b/b02/fixtures/*.json`：`command` 字段由不存在的 `python main.py eval ...` 改为可执行的 `python report_check.py --report ... --out ...`。
- `code/shiguang/track-b/b02/EVAL_PROTOCOL.md`、`fixtures/README.md`、`README.md`、`RUNS.md`、`CHECKLIST.md`：统一“评测集”；删除“公共源未冻结/尚未落地/冻结后补封装”等过期表述，写明公共源与数据管道包已落地；补充必做 3 的可执行入口、禁用术语失败语义与退出码。

## 第 2 轮修改（2026-12-23）

- `book/common/evaluation/body.qmd`（§2 指标落地、§5 软件测试、§6 生成评测、§7 指标落地、§8 共享代码）：§2 排序指标写明 MRR 不按 K 截断；§5 目标改为“五个例子”；§5 训练 smoke test 补“能保存与加载”；§6 judge 偏差“风格、自我偏好”改为“格式、自偏好”；§7 校准改写为：可靠性图/Brier 见基础册第 29 章 L3、ECE 定义见本节、Platt/Isotonic 基础册只点名、用法查 scikit-learn 校准文档，删除“不纳入本章验收”与“C 册”字样；§8 “fixtures/ 文件名以 fixture_ 开头”改为“数据夹具以 fixture_ 开头（contract.json 为契约配置）”。
- `book/common/evaluation/wrapper-b.qmd`：读法补基础册第 25 章（区间/bootstrap）回链；章末命令口径补 `code/shiguang/common/data-pipeline/README.md`；必做 3 改为在数据管道目录下带 `--out-dir`/`--contract` 的完整命令（含随机切分对照）。
- `book/track-b/02-evaluation-system.qmd`、`book/track-c/02-evaluation-system.qmd`：同步上述 body 与 wrapper 修改（沙箱未能执行 `build_track_common.py`，手工对齐，待调度方复跑 `--check` 确认 0 diff）。
- `code/shiguang/common/evaluation/metrics.py`、`README.md`、`tests/test_evaluation.py`：明确 MRR 不按 K 截断并补“首个相关位置在 K 之后”的测试；README 夹具声明改为“数据夹具以 fixture_ 开头，contract.json 为契约配置”。
- `code/shiguang/track-b/b02/EVAL_PROTOCOL.md`：复跑命令拆为“字段核对命令”与“评测/门禁复跑命令”，注明前者只核对字段、不执行评测或门禁。

## 第 3 轮修改（2026-12-23）

- `book/common/evaluation/body.qmd` §7 节目标与正文：校准/区间对照是否纳入本册 L2 改为以各册 wrapper 与验收为准（去除对 C2 的 L2 冲突）；§7 补 scikit-learn 校准官方链接。
- `book/common/evaluation/wrapper-b.qmd` 章末“最新文档”补 scikit-learn 概率校准链接；B2/C2 生成章同步。
- `code/shiguang/common/evaluation/README.md`：删除过期的 `pass_all/overall` 说明，改写为“主指标 + 护栏指标/汇总口径”；§7 未验证项更新为“上一轮已实跑、本轮修改后待调度方复跑”。
- `code/shiguang/common/evaluation/RUNS.md`、`CHECKLIST.md`、`review-record.md`：标注“上一轮 20 passed；本轮新增 `test_mrr_is_not_truncated_by_k` 后共 21 条，待调度方复跑更新”，不再把旧 20 passed 写成当前状态。

## 第 4 轮修改（2026-12-23）

- `book/common/evaluation/body.qmd` §7 节目标与正文：可靠性图/Brier 见基础册第 29 章 L3；ECE 明写“定义见本节，基础册第 29 章未讲 ECE”；Platt/Isotonic 写“基础册只点名，用法查 scikit-learn 校准文档 <https://scikit-learn.org/stable/modules/calibration.html>”；校准对照改为中性口径“需要对照时按共享包 `calibration` 子命令做对照、不重推公式；是否纳入本册 L2 以各册 wrapper 与验收为准”，保留 B2 wrapper 的 L2 校准要求。
- `book/common/evaluation/wrapper-c.qmd` 读法与 B2/C2 生成章同步（C2 前置改为“第 29 章（可靠性图/Brier 在 L3）建议补读”）。
- 本 review record 范围与 CHECKLIST 第 21 行同步为当前正文口径。

## 未验证项

- 本轮修改后 `report_check.py`、`pytest`、`ruff check`、`ruff format --check`、`compileall`（b02 与 common/evaluation）未在作者环境运行（沙箱拦住命令），**待调度方实跑**；`RUNS.md` 已标注。
- `build_track_common.py --check`、`check_track_common.py`、`check_merged_numbering.py`：本轮同步了 body/wrapper 与两生成章，待调度方实跑确认 0 diff。
- `quarto render book/track-b` 未运行；全章 CJK 字数本轮未统计。
- macOS/Linux、远端 CI、跨机器版本差异未验证。
