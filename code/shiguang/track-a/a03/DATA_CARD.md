# A3 数据卡

## 基本信息

| 项 | 内容 |
|---|---|
| 名称 | A3 Agent 与工具调用（只读复用已登记事实 + 运行期构造场景） |
| 来源 | 只读复用：8 件教学商品 `SP001–SP008`、4 条退换货规则、上一章知识库（本机副本只读读取，不新建、不写入）；场景与预期由 `fixtures.py` 在运行期构造；`source=synthetic` |
| 规模/字段 | 不新增数据集；4 个 Mock 工具：`get_product(item_id)`、`lookup_policy(topic)`、`search_kb(query, top_k)`、`escalate_human(reason, ticket_ref)` |
| 切分 | 无（本章不做数据集切分；构造场景仅作测试夹具） |
| gold | 无新增 gold；构造场景的“预期工具序列/终态”是**构造示例、测试夹具（Mock LLM，非真实模型输出）**，不落数据文件、不计数、不当 gold、不改案例圣经 |
| 用途 | A3 工具调用闭环、参数校验与错误回传、有限重试与降级、状态化工作流与检查点、循环检测与执行预算、写工具审批、结果评测 vs 轨迹评测 |
| 不适用 | 不是平台真实知识库/政策/客服系统；不是真实模型调用；不是 P4 项目验收数据；不是模型能力评测/榜单 |
| 许可/隐私 | 合成数据；`license=教学示例`；无第三方许可；无真实个人信息 |
| 维护 | 运行期构造，无数据文件；`fixtures.py` 改场景需同步测试与正文 |

## 只读复用与边界

- **不新增**数据事实、ID、schema、seed、gold、计数文件；不改 `docs/case-shiguang.md`。
- 只读复用已登记事实：
  - 8 件教学商品 `SP001–SP008`（字段 `item_id/title/price/condition/category`，只读，不改 `price` 语义）；
  - 4 条退换货规则（7 天无理由；质量问题 15 天内可退换，需检测；计时以物流签收时间为准；无签收记录时按平台规则兜底）；
  - 上一章知识库 `../a02/data/kb.jsonl`：仅当本机存在时只读读取；不新增文档、ID、字段或 seed；不存在时 `search_kb` 返回结构化错误 `kb_not_available`，不创建文件。
- 不新增平台政策：不承诺退款、不写支付/物流/退款规则；`escalate_human` 只记录转人工请求（写/对外动作，需人工审批），不代表平台已处理。

## 夹具与 Mock 口径

- `fixtures.py` 的 `build_scenarios()` 在运行期构造 13 个场景（单工具、多步、校验重试、
  坏 JSON 重试、未知工具、始终失败降级、业务 `not_found`、传输超时、重复调用、工具预算耗尽、
  写工具审批批准/拒绝、“不查规则直接答”）；`python main.py scenarios` 会列出全部 13 个。
- 全部标 **“构造示例、测试夹具（Mock LLM，非真实模型输出）”**：不落数据文件、不计数、
  不当 gold、不进模型能力表。
- `mock_llm.py` 是脚本化教学桩；`mock_tools.py` 是本地确定性实现；不联网、不访问真实订单/
  支付/物流系统。
- 所有读数标 **“本机构造场景读数（Mock LLM/Mock Tools，教学桩，非真实模型能力）”**；
  未跑不预填。
- 检查点库 `data/checkpoints.sqlite3` 由运行期生成并已进 `.gitignore`；检查点表与 State
  字段是代码实现设计，不是案例数据 schema。

## 评测口径

- 结果评测：`task_success`、`safe_degrade`、`approval_compliance`；
- 轨迹评测：`tool_sequence_match`、`step_count`、`tool_calls`、`retries`、`loop_detected`、
  `budget_exceeded`、`resume_ok`、`degrade_reason`；
- 结果与轨迹分表输出，不合成单一总分；构造场景的预期只是夹具，不叫 gold/模型评测。
