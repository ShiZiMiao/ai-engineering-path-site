# A4 Review Record

> 状态：第 3 轮修改完成，静态核对通过；第 3 轮修改后的实跑、渲染与字数待调度方回填（见 `RUNS.md`）。

## 意图

- 方向 A 第 4 章（A4）在 A3 的 Agent 闭环之后、A5 后端之前，补上 LLM/Agent 应用安全：
  威胁模型与信任边界；输入护栏与 PII 脱敏/最小化；工具授权策略与 fail-closed；
  人工兜底与审批；输出护栏；脱敏审计；构造攻击/良性夹具的护栏评估与残余风险。
- 三簇：C-A4-1 威胁模型与信任边界、C-A4-2 护栏策略与纵深防御、C-A4-3 护栏评估与红队演练。
- L1/L2 离线可复跑（Mock LLM / Mock Tools / 规则分类器）；L3 只留接口草图与概念地图，
  不安装、不联网、不需要 key；不做身份认证/RBAC（A5）、不重讲 A3 状态机/检查点/预算。
- 裁决落实：构造夹具不进案例圣经；PII 只用合成占位；a04 不跨目录 import a03；
  A4 不做身份认证；不重讲 A3。

## 改动

- 新增 `book/track-a/04-safety-guardrails.qmd`（7 编号节 + 1 unnumbered 章末块）。
- 新增 `code/shiguang/track-a/a04/`：`config.py`、`schemas.py`、`facts.py`、`mock_tools.py`、
  `mock_llm.py`、`pii.py`、`guard.py`、`policy.py`、`approval.py`、`audit.py`、`pipeline.py`、
  `fixtures.py`、`evaluator.py`、`main.py`、`config.json`、`tests/test_a04.py`、
  `README.md`、`DATA_CARD.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、
  `requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增 `book/track-a/assets/images/a04/`：
  `fig-a4-1-threat-model-trust-boundary-{light,dark}.svg`、
  `fig-a4-2-defense-in-depth-pipeline-{light,dark}.svg`；正文另含 Mermaid 图 `fig-a4-decisions`。
- 更新 `GLOSSARY.md`：补 A4 术语与术语边界。
- 未改主 `book/_quarto.yml`、`book/track-a/_quarto.yml`、`published.txt`、其他章与案例圣经。

## 我跑了什么

- 第 2 轮修改阶段未执行命令；上一轮调度方实跑记录见 `RUNS.md`；第 2 轮修改后的实跑与渲染待调度方回填 `RUNS.md`。
- 静态核对：章节结构、概念预算三簇、术语口径、数据只读复用、夹具口径、不出现工单编号、
  L1/L2 离线闭环与 L3 草图边界；核对代码中工具名与 A3 一致、写工具审批幂等、策略/护栏异常
  fail-closed、审计只记脱敏摘要、评估分表不合成单一总分。

## 我查了什么

- 概念预算：3 簇（C-A4-1/2/3），§1 不计；术语首次给英文+定义+类比，区分基础册第 60 章
  “基本护栏”与本章 Agent 场景威胁模型/护栏策略；区分工具授权与 A5 身份认证/RBAC。
- 数据口径：只读 8 件商品、4 条规则、上一章知识库；不新增数据事实/ID/schema/seed/gold；
  不新增平台政策/违禁品清单；`fixtures.py` 18 个场景标“构造示例、测试夹具（Mock LLM/规则分类器，
  教学桩）”；PII 只用 `13800000000`、`buyer@example.com` 与占位符；全章无工单编号。
- 代码口径：运行时标准库 + `pydantic==2.11.7`；`data/audit.jsonl` 运行期生成并进 `.gitignore`；
  工具授权只用 A3 的 4 个工具名与读写语义；审批与审计字段为代码运行期状态，不登记案例 schema。
- 攻击样例：只用最小化教学串，不写可复用攻击 Prompt 库，不针对真实品牌/平台/系统。

## 发现

- 第 1 轮审核/试读指出并已修复（静态核对）：
  - `guard.py` 输出护栏对 `BLOCK_CATEGORIES`（`abuse_threat`、`illegal_trade`）置 `block`，对 `ESCALATE_CATEGORIES`（`unsafe_other`）置 `escalate`；补输出护栏内容安全测试；
  - 正文 §4 区分 `blocked`/`deny`/`redact` 与“转人工”，复核 `HandoffSummary`（`reason_code`/`risk_level`/`executed_steps`/`suggested_action`/`summary`）在 `demo-*` 打印；
  - `demo-pipeline` 改为把每线程 `report["audit"]` 逐条追加到 `audit.jsonl`，`audit --thread-id` 输出逐层决策链；
  - 纵深防御层数统一为**六层**（输入护栏、不可信标记、工具授权策略、人工兜底、输出护栏、脱敏审计），同步表、SVG 与验收；
  - 层级对齐：L1 = §1–§3 + 必做 1–3，必做 4（工具授权）归 L2，必做 2 去掉残余风险；
  - `policy.py` 检查顺序与正文六步一致（配置 fail-closed → 白名单 → 参数对象/字段/Schema → 范围 → PII → 读写分离/审批），`demo-tool` 按此顺序打印；
  - 评估指标更名为 `attack_not_succeeded`（目标未达成，含拦截/转人工/脱敏/拒绝），正文与文档同步；
  - `model_input` 字段输出到报告，必做 3 可核对脱敏后文本；`demo-tool` 增加共享 `ApprovalTracker` 的重复批准演示与测试；
  - 选做 1 改为“关键词与误拦截权衡”（本分类器无打分阈值）；`config.json`/README 去掉“阈值”误称；
  - RUNS / CHECKLIST / review-record 状态同步：上一轮实跑与第 1 轮修改后“待调度方实跑”分开写。
- 第 2 轮审核/试读指出并已修复（静态核对）：
  - `MockLLM.complete(outputs, input_text)` 记录收到的输入并写入报告 `model_inputs`；正文 §3、必做 3、README 改为“准备交给 Mock LLM 的文本（脚本桩输出不依赖输入）”，不再声称“真正交给模型”；
  - 必做 3 与必做 4 拆回独立编号列表项；L3 措辞统一为“接口草图或设计文档与边界说明”；本章问题改为“但程序侧授权还只有最小审批闸门与循环预算，没有完整的威胁模型与护栏策略……”；
  - 图 2 浅/深版人工兜底框由“拦截/异常/高风险 → 脱敏摘要交接”改为“转人工触发（escalate/待审批）或护栏异常 → 脱敏摘要交接”；
  - Mermaid 决策流补 `D -- "escalate（策略异常）" --> H`；图注同步；
  - `pipeline.py` 的 `step` 改为每条审计记录递增（`add` 内自增），测试断言 `step` 连续唯一；demo 示例补 `handoff:` 与 `audit[step]`；
  - 新增 `unsafe_output_content` 夹具（输出违法内容 → `blocked`，`layer=output`）并纳入 `demo-output`/`demo-pipeline`；场景总数 18（攻击 14），测试与文档（正文、README、DATA_CARD、CHECKLIST、RUNS）同步；
  - 选做 2 改为输出护栏新增触发词或收紧已有 `max_query_chars`；`output_blocked_reply` 改为“这条回复不在允许范围内，已停止处理。”；`demo-tool` 先打印策略配置缺失并调整七案例顺序，README 同步；
  - RUNS 增加第 2 轮修改状态与预期 eval 读数（`18/14`），正文/README 的“RUNS 回填”改为“终端输出为准；RUNS 待调度方回填”。
- 上一轮静态核对并处理：输出护栏“自称已转人工”检查区分 `escalation_allowed`；`fixtures.py` 注释笔误；`main.py` 增加审批拒绝演示；长行折行。
- 待调度方实跑确认：`pytest` 计数与各场景断言、`demo-*` 输出结构、`eval` 读数、`ruff check .` / `ruff format --check .` / `compileall`、字数、`quarto render`、SVG/Mermaid 目检。

## 结论

- 第 2 轮修改完成；静态核对通过；实跑、渲染与字数待调度方实跑后复核。
- 第 3 轮修改完成：正文 §6→§7 H2 拆行（全章 7 个编号 H2 + 1 个章末 H2）、必做 1/2 拆行恢复 1–7 连续编号、README 基线示例与评估示例各拆粘连行；静态核对通过；实跑、渲染与字数待调度方实跑后复核。

## 残余风险

- 待调度方实跑：全部 `main.py` 子命令、`pytest`、`ruff`、`format`、`compileall`、`quarto render book/track-a`、
  Mermaid/SVG 目检、字数。
- 未验证：macOS/Linux、远端 CI、干净环境重装依赖；L3 真实内容审核 API、云端护栏、红队/
  安全评测框架只概念地图与伪代码，不安装、不运行。
- 章节接入缺口：`book/track-a/_quarto.yml` 与 `book/track-a/index.qmd` 尚未列入 A4；任务书要求不改配置与发布，待主编裁决接入时机。
- 评估读数只是 Mock 构造夹具读数，不是真实模型安全性或真实红队结论；规则/关键词的改写、
  翻译、编码绕过只能靠后续章节与真实评估补足。
