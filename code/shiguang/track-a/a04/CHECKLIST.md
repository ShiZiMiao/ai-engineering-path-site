# A4 完成自检清单

> 状态：第 3 轮修改已完成，静态核对通过；第 3 轮修改后的命令、测试、渲染与字数**待调度方实跑**（见 `RUNS.md`）。未验证项如实保留，不写“已通过”。

| 门 | 检查 | 状态 |
|---|---|---|
| G1 结构 | H1 `# 安全与护栏（LLM/Agent）`（不写章号）；7 编号节 + 1 unnumbered 章末块；前置 A1/A2/A3 + 基础册第 59–62 章；跨章引用无悬空 | 通过（静态核对）；未改 `book/_quarto.yml`、`book/track-a/_quarto.yml`、`published.txt` |
| G2 代码 | `demo-baseline` / `demo-input` / `demo-tool` / `demo-output` / `demo-pipeline` / `eval` / `audit`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` | **待调度方实跑**（第 3 轮修改后） |
| G3 事实 | 只读复用 8 件商品、4 条规则、上一章知识库（只读）；不新增数据事实/ID/schema/seed/gold；不新增平台政策/违禁品清单；构造夹具标“构造示例、测试夹具（Mock LLM/规则分类器，教学桩）”；不出现工单编号数据 | 通过（静态核对）；18 个构造场景（良性 4、攻击 14） |
| G4 教学 | 3 个概念簇 C-A4-1/2/3；“真实一天”§1 不计簇；L1 = §1–§3 + 必做 1–3，L2 = §1–§7 + 必做 4–7；无“显然/易得/众所周知”；练习分必做/选做/挑战 | 通过（静态核对）；层级标记已与 §4 的 L2 目标对齐 |
| G5 一致 | 术语首次给英文+定义+类比；与基础册第 60 章“基本护栏”区分；工具授权 ≠ 身份认证/RBAC（A5）；“六层纵深防御”在正文/表/图/验收统一为六层；`blocked`/`deny`/`redact` 与“转人工”区分；评估指标 `attack_not_succeeded` | 通过（静态核对）；`GLOSSARY.md` 已补 A4 术语与边界 |
| G6 工程 | 类型注解、logging、config、pytest、README/DATA_CARD/RUNS/CHECKLIST/review-record；`.gitignore` 覆盖 `data/` 审计日志；不跨目录 import a03 | 通过（静态核对）；CI `track-a.yml` 未改 |
| G7 时效/算力 | 工具层只给地图与官方入口并标“写作时主流做法/未验证”；CPU-only；安装依赖需联网一次、装好后运行时离线无 API key；L3 只留草图/地图并标未验证 | 通过（静态核对） |
| G8 AI 审查 | review-record 按固定字段写；未实跑项如实标“待调度方实跑/未验证” | 通过（静态核对） |

## 第 1 轮修改落实

- 输出护栏内容安全：`guard.py` 的 `guard_output` 对 `BLOCK_CATEGORIES` 置 `block`，`ESCALATE_CATEGORIES` 置 `escalate`；补 2 条输出护栏测试。
- 人工兜底边界：正文 §4 区分 `blocked`/`deny`/`redact` 与转人工；新增 `HandoffSummary`（`reason_code`/`risk_level`/`executed_steps`/`suggested_action`/`summary`）并在 `demo-*` 打印 `handoff:`。
- 审计逐层：`demo-pipeline` 把 `report["audit"]` 逐条追加到 `audit.jsonl`，`audit --thread-id` 输出逐层决策链。
- 层级对齐：L1 = §1–§3 + 必做 1–3；必做 4（工具授权）归 L2；必做 2 去掉“残余风险”要求。
- 指标名称：`blocked_or_escalated` / `attack_blocked` 改为 `attack_not_succeeded`，文档说明“目标未达成 ≠ 被拦截”。
- 记录一致：RUNS 区分“上一轮实跑”与“第 1 轮修改后待调度方实跑”；CHECKLIST / review-record 同步。

## 第 2 轮修改落实

- `model_input` 真正传入 `MockLLM.complete(..., input_text)` 并在 `report["model_inputs"]` 留存；正文/README 说明 Mock LLM 是脚本桩、输出不依赖输入；`test_a04.py` 断言 `model_inputs` 与脱敏文本一致。
- 必做 3 与必做 4 拆回独立编号列表项。
- 图 2 浅/深版人工兜底框改为“转人工触发（escalate/待审批）或护栏异常 → 脱敏摘要交接”。
- Mermaid 决策流补 `D -- "escalate（策略异常）" --> H` 分支；图注同步。
- 审计 `step` 改为 `add` 内逐条递增，`test_audit_chain_has_multiple_layers_and_roundtrips` 断言 `step` 连续唯一。
- demo-input/README 示例补 `handoff:` 与审计步号；示例省略处用 `...` 标注。
- L3 措辞统一为“接口草图或设计文档与边界说明”。
- 本章问题改为“但程序侧授权还只有最小审批闸门与循环预算，没有完整的威胁模型与护栏策略……”。
- 新增 `unsafe_output_content` 构造夹具（输出违法内容 → `blocked`，`layer=output`），纳入 `demo-output` 与 `demo-pipeline`；场景总数 18（攻击 14），测试与文档同步。
- 选做 2 例子改为输出护栏新增触发词，或收紧已有 `max_query_chars`。
- `output_blocked_reply` 改为“这条回复不在允许范围内，已停止处理。”；正文 §5 说明 `block` 返回拒绝话术、`escalate` 返回转人工话术。
- `demo-tool` 先打印策略配置缺失，再按白名单→额外字段→Schema→范围→PII→写审批→允许读的顺序打印；README 同步。
- RUNS 增加第 2 轮修改说明与预期 eval 读数（18/14），正文/README 的“RUNS 回填”改为“终端输出为准；RUNS 待调度方回填”。

## 第 3 轮修改落实

- 正文 §6 末句与 §7 标题拆行：`**...残余风险要写下来。**` 单独成段，`## 边界、交付与下一章` 独立 H2，全章恢复 7 个编号 H2 + 1 个 unnumbered 章末 H2。
- 必做 1 与必做 2 拆行，恢复 1–7 连续编号（1 后换行，2 独立列表项）。
- README 基线示例标题与 `[direct_injection]` 拆行。
- README 评估示例首行与 `攻击侧（按类别）：` 拆行。

## 字数

- 第 3 轮修改有增删，`scripts/count_cjk.py book/track-a/04-safety-guardrails.qmd` **待调度方实跑复核**（目标 8,000、硬上限 8,300）。

## 已知未验证 / 待回填

- `demo-*` / `eval` / `audit`、`pytest`、`ruff`、`format`、`compileall`：**待调度方实跑**。
- `quarto render book/track-a`、Mermaid 渲染、浅/深色 SVG 目检：待调度方实跑（A4 尚未接入 `_quarto.yml`，待主编裁决接入）。
- 字数复核：待调度方实跑。
- macOS/Linux、远端 CI、干净环境重装依赖：未验证。
- L3：真实内容审核 API、云端护栏、真实红队/安全评测框架：不安装、不运行（只概念地图与伪代码，未验证）。
