# B14 review record

> 写作会话未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`build_track_common.py --check` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 待调度方在 `code/shiguang/track-b/b14/` 实跑后回填命令、结果、退出码、未验证项与日期；本节当前留空占位。

## 意图

为方向 B 第 14 章（B14）《合规与风险》新增 B 册 wrapper `book/common/compliance-risk/wrapper-b.qmd`、生成章 `book/track-b/14-compliance-risk.qmd` 与 B 册薄封装 `code/shiguang/track-b/b14/`；公共核心 `book/common/compliance-risk/body.qmd` 的 `C3`/`C5` 映射未改，映射在 wrapper，公共源修改请求已提；第 5 轮按审核在 `body.qmd`、`wrapper-b.qmd` 与生成章同步恢复 §2/§3/§6/§7 收口段与章末“主流做法”段（此前被外部回退），公共代码未改。

## 改动

- 新增 `book/common/compliance-risk/wrapper-b.qmd`：YAML `crossref`、H1 `# 合规与风险`、一行层级摘要 + 折叠 callout（含公共源索引）、§1“这份工作的真实一天”（推荐模型上线评审，含第三方基座与生成标题/描述；教学构造）、固定收束句、共享标记、章末练习与验收。
- 新增生成章 `book/track-b/14-compliance-risk.qmd`：共享段取 `body.qmd`（原样嵌入，不手改）。
- 新增 `code/shiguang/track-b/b14/`：`release_compliance.py`（`run`/`defects`/`release`，`--keep-release`、`--stages` 单阶段）、`practice.py`（4 个 B 侧 TODO：`release_gate`、`license_decision`、`risk_levels`、`user_data_gaps`）、`tests/test_b14.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`。
- `book/track-b/_quarto.yml` 只加一行 `- 14-compliance-risk.qmd` 供本地预览；不改主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`、`modules.json`；第 5 轮因预览已开，在 `book/track-b/index.qmd` B13 后补 `- [B14 合规与风险](14-compliance-risk.qmd)`。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`quarto render`/`build_track_common.py --check` **未运行**；仅用 `grep`/`sed`/`head`/`tail` 静态核对：生成章共享段与 `body.qmd` 逐行一致（`diff` 0 差异）、共享标记恰好一对且之间只空行（wrapper 行 37/39，生成章行 37/332）、方向名/裸章号/手写图表号/`§N`/内部案例编号扫描 0 命中、`C3`/`C5` 只出现在 wrapper 两处映射与原 body 原文。

## 我查了什么

- 核对任务书与四条编辑裁决：C3/C5 映射两处（「本章怎么读」与 §1）、§1 场景（推荐模型 + 第三方基座 + 生成标题/描述，风控只作内容风险清单条目）、薄封装三模式与 `--keep-release` 语义、四档建议与 `all_ok_requires_human_gate` 命名、示例参数与“不替代法务与发布决策”声明。
- 核对公共 `main.py` 六子命令参数与输出字段（`items`/`cases`/`high_risks`/`incident_id`/`reporting_decision`/`completeness`/`overdue`/`blocked`/`skipped`），使 `_build_args` 与 `_run_one` 一一对应。
- 核对公共夹具对应用例预期：`license_ok` 4 条、`safety_ok` 4 条、`risk_ok` 高风险 `CX-risk-001`/`CX-risk-003`、`incident_ok` 为 `not_required` 且 `completeness=1.0`、`review_ok` 为 `ok_with_skip`（`pending_legal_review` 与 `not_reviewed` 跳过）、缺陷夹具 `review_bad` 的 `overdue=["CX-item-101"]`、`blocked=["CX-item-102"]` 与 `third_party_audit` 在 `skipped`。

## 发现与已知限制

- 公共 `body.qmd` 原行 65/71/141/169/253 的 `接 C3/C5`/`对照 C3/C5` 已在第 7 轮按试读意见改为中性表述（“接发布门与日志/追踪（对应前置章）”等），B14/C6 生成章共享段同步；wrapper 只按 B11/B13 章名回链。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实法务/备案/审核服务；运行类检查**待调度方实跑**。
- 第 5 轮核对：`body.qmd`、`wrapper-b.qmd`、`14-compliance-risk.qmd`、`06-compliance-risk.qmd` 均含 9 条“即达标”收口段，`wrapper-b.qmd` 与 `14-compliance-risk.qmd` 章末含“本章写作时的主流做法……请查最新官方文档”及 NIST/OECD/UNESCO/OWASP 链接；`GLOSSARY.md` 19 条合规术语缺项（待法务确认、合规台账、许可链、来源证据、内容审核、申诉、数据出域、风险接受、合规事件、证据保全、报告决策、纠正措施、持续复核、版本指针、例外管理、第三人检查、生成合成内容标识、可见标识、披露）登记为公共源修改请求，责任方为公共源 `compliance-risk` 维护方；`book/track-b/index.qmd` 已补 B14 目录项。
- 第 6 轮核对：发现第 5 轮写入的收口段与章末主流做法段在 01:23:46 被外部重生成/覆盖（`body.qmd`、`wrapper-b.qmd`、生成章时间戳一并变为 01:23:46–47）；本轮已重新写回 `body.qmd`（§2/§3/§6/§7 四条收口段）、`wrapper-b.qmd`（章末主流做法段）、`14-compliance-risk.qmd`（四条收口段 + 章末主流做法段）与同源 `06-compliance-risk.qmd`（四条收口段），四处均含 9 条“即达标”，wrapper-b 与生成章章末各 1 段主流做法；`GLOSSARY.md` 已在 B12 条目后补 19 条合规术语（首次出现标 B14，同源 C6），待主编确认归属。
- 第 7 轮小修：`body.qmd` 5 处 `C3/C5` 内部编号改为中性表述（“接发布门与日志/追踪（对应前置章）”/“对照发布门与日志/追踪（对应前置章）”）；`wrapper-b.qmd` 与 `14-compliance-risk.qmd` 的公共源说明不再用 `C3`/`C5` 指代、删去 `A16/C6` 内部编号（改“同源公共章只共用本核心”）；`06-compliance-risk.qmd` 共享段同步 5 处口径，四处“即达标”仍各 9 条。
- 第 8 轮小修（针对外部覆盖后缺失内容）：`body.qmd` 补回 L3 表四行（监管备案 / 报告、治理审计 / 认证、数据处理协议 / 跨境评估、外部红队 / 安全评估）与 L3 官方入口链接句、L3 边界段；补回排查表“申诉无记录”行；`wrapper-b.qmd` 补回自检第 7、8 题；`14-compliance-risk.qmd` 与同源 `06-compliance-risk.qmd` 共享段同步，同源共享段一致；“即达标”仍各 9 条。
- 第 9 轮小修：`wrapper-b.qmd` 与 `14-compliance-risk.qmd` 补回选做 1/3 与“🔴 挑战”小节两项（选做编号 1/2/3 与验收一致）；`body.qmd`、`14-compliance-risk.qmd`、`06-compliance-risk.qmd` 共享段补回术语“；类比：……”（合规/治理、许可/授权、法域、去标识化/匿名化/合成数据、内容安全/内容审核、申诉、风险评估/数据出域、风险接受、夹具/契约，共 16 处）、基础册第 13/15/36/58 章回链、契约不内置许可结论/阈值/天数/法域规则、册内串场脚本 `--mode run` 只保留 `skipped` ID、排查表用户数据来源清单与“对照发布门与日志/追踪（对应前置章）”及“教学类别当平台清单”行；“即达标”仍各 9 条。
- 第 10 轮修改：`book/track-b/_quarto.yml` 在 `13-monitoring-mlops.qmd` 后补 `- 14-compliance-risk.qmd`（预览构建包含 B14）；`book/track-b/index.qmd` 在 B13 后补 `- [B14 合规与风险](14-compliance-risk.qmd)`；`GLOSSARY.md` 在 B12「灰度（发布） / Canary」后恢复 19 条 B14 合规术语（待法务确认、合规台账、许可链、来源证据、内容审核、申诉、数据出域、风险接受、合规事件、证据保全、报告决策、纠正措施、持续复核、版本指针、例外管理、第三人检查、生成合成内容标识、可见标识、披露，首次出现标 `B14（同源 C6）`）。另注：公共正文已按主编字数裁决（`pipeline/rounds/book/b14-cap.md`）压缩至上限内，节末“即达标”收尾句属已授权删减项；本轮未改正文。

## 结论

wrapper、生成章与 `b14` 薄封装已落盘；共享段与公共 body 一致；静态核对通过；运行类检查待调度方复跑。
