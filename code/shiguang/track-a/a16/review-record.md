# A16 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`build_track_common.py --check`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 待调度方在 `code/shiguang/track-a/a16/` 实跑后回填命令、结果、退出码、未验证项与日期；本节当前留空占位。

## 意图

为方向 A 第 16 章（A16）《合规与风险》新增 A 册 wrapper `book/common/compliance-risk/wrapper-a.qmd`、生成章 `book/track-a/16-compliance-risk.qmd` 与 A 册薄封装 `code/shiguang/track-a/a16/`；公共核心 `book/common/compliance-risk/body.qmd` 只读未改，A 册名词映射在 wrapper；公共代码与公共夹具未改。

## 改动

- 新增 `book/common/compliance-risk/wrapper-a.qmd`：YAML `crossref`、H1 `# 合规与风险`、轻量章首 + 折叠 callout（含公共源与 A 册名词映射）、§1“这份工作的真实一天”（构造教学场景：AI 生成回复摘要/建议回复，第三方基座 + 内部知识库 + A4 技术护栏；教学构造）、固定收束句、共享标记恰好一对且中间只空行、章末练习与验收（必做 8 / 选做 3 / 挑战 2 / 验收 L1/L2 / 自检 8 题 / 用时 / 下一章问题 A17《产品化：发布助手》 / 主流做法）。
- 新增生成章 `book/track-a/16-compliance-risk.qmd`：共享段取 `body.qmd`（原样嵌入，不手改）。
- 新增 `code/shiguang/track-a/a16/`：`app_compliance.py`（`run`/`defects`/`launch-review`，`--keep-launch-review`、`--stages` 单阶段）、`practice.py`（4 个 A 侧 TODO：`launch_recommendation`、`label_missing_fields`、`risk_levels`、`user_data_gaps`）、`tests/test_a16.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`。
- 预览挂载：按 A15/B14 先例补 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 的目录项与 `.github/workflows/track-a.yml` 的 a16 依赖安装与离线循环；未动主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`www/book/common/modules.json`，不发布。
- `book/common/modules.json` 的 `compliance-risk.targets.a.pending` 由调度方改 `false`，本章未改。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`build_track_common.py --check` **未运行**；仅静态核对：wrapper 共享标记恰好一对、中间只空行（行 38/40）；生成章共享段与 `body.qmd` 同源组装、不手改；wrapper 中 B14/C6 只出现在章首 callout 与选做 1 / 验收 L3 边界；无具体法规名称/条文/罚款数字/法域结论；无“合规通过/已合规/允许上线”。

## 我查了什么

- 核对五项裁决：A17 统一《产品化：发布助手》；监管要点只写风险类别/判断问题/记录字段/责任分工，L3 六类均标“未验证、可跳过、不纳入统一验收”；零新增图、不建 `assets/images/a16/`；§1 为回复摘要/建议回复构造教学场景且与 A17 标题/描述生成分开，A4 只作技术护栏回链；预览三处接线在起草交付阶段完成，发布文件不动。
- 核对公共 `main.py` 六子命令参数与输出字段（`items`/`cases`/`high_risks`/`incident_id`/`reporting_decision`/`completeness`/`overdue`/`blocked`/`skipped`），使 `_build_args` 与 `_run_one` 一一对应。
- 核对公共夹具预期：`license_ok` 4 条、`safety_ok` 4 条、`risk_ok` 高风险 `CX-risk-001`/`CX-risk-003`、`incident_ok` 为 `not_required` 且 `completeness=1.0`、`review_ok` 为 `ok_with_skip`（`pending_legal_review` 与 `not_reviewed` 跳过）；缺陷夹具 `review_bad` 的 `overdue=["CX-item-101"]`、`blocked=["CX-item-102"]`，`third_party_audit` 在 `skipped`。
- 核对文档—代码接口：README 命令链与 `build_parser()` 的 `--mode run|defects|launch-review`、`--stages`、`--license-ledger`/`--label-ledger`/`--safety-cases`/`--taxonomy`/`--risk-assessment`/`--incident-report`/`--review-ledger`、`--contract`、`--defects-dir`、`--launch-review-dir`、`--keep-launch-review`、`--out` 逐项一致。
- 核对 `practice.py` 4 个 TODO 与 `tests/test_practice.py` 断言一致。

## 发现与已知限制

- 公共 `body.qmd` 只读未改；A 册映射（发布门=A13、日志/追踪=A5+A15、数据卡=A11、模型卡/实验记录=A15、评测集=A12）在 wrapper 章首 callout 与 §1 收束句；共享正文“特征”按公共口径保留，不展开特征平台。
- 公共正文没有改动，B14/C6 生成章共享段不变。
- `GLOSSARY.md` 合规术语当前归 `B14（同源 C6）`，A16 同源复用，未改术语表。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实法务/备案/审核服务；运行类检查**待调度方实跑**。
- 篇幅：公共 `body.qmd` 去代码约 6,213 CJK；wrapper §1+章末静态粗计 599+1,455=2,054 CJK（目标 1,700–1,800、硬上限约 2,087）；生成章去代码去章首粗计约 8,264 CJK（硬上限 8,300）。均以 `scripts/count_cjk.py` 实跑为准，若超限再压 wrapper，不改 body。

## 结论

改动口径已在 wrapper、生成章、a16 代码、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
