# A21 测试夹具数据卡

> **性质**：静态 JSON **测试夹具/构造示例**，不是数据集、不是题库、不是公司面经，**不进入案例圣经**；不新增案例数据事实，不用于面试、招聘或录用结论。
> **口径**：七类问题域、六类业务场景、`allowed_steps` 五值、`required_steps` 三值、`min_steps` 四与 `max_answer_seconds` 均为**教学示例参数**，不是面试评分标准或公司流程。

## 1. 生成与复跑

- 生成方式：无。`fixtures/` 为仓库内静态文件，只读，无 `GEN_SEED`、不在运行时生成。
- 复跑命令：`python main.py summary --fixtures fixtures`（在 `code/shiguang/track-a/a21` 目录执行）。
- 本目录夹具独立自持：不引用、不复制 A1–A20 或 `track-b/b17` 任何夹具文件；前缀 `CQ`/`SQ`/`EQ`。

## 2. 规模与字段

| 夹具 | 设定 |
|---|---|
| `contract.json` | 检查规则与示例参数：概念必需字段与七类 `topic`、场景必需字段与六类 `scenario_type`、表达必需字段与 `allowed_steps`/`required_steps`/`min_steps`、过度声称词与红线词、`example_params.max_answer_seconds=120` |
| `concepts_ok.json` / `concepts_bad.json` | 正常 `CQ0001`（`answered`，RAG）、`CQ0002`（`answered`，安全）、`CQ0003`（`unverified`，成本，带说明）；坏夹具 `CQ9001–CQ9003` 构造 topic 未知、缺结论/机制/业务落点/常见坑/边界/来源回链、过度声称词、未验证缺说明 |
| `scenarios_ok.json` / `scenarios_bad.json` | 正常 `SQ0001`（RAG 回答问题）、`SQ0002`（成本延迟）均 `answered`；坏夹具 `SQ9001–SQ9003` 构造场景类型未知、缺目标/口径/基线/评估/护栏/边界、过度声称、未验证缺说明 |
| `expression_ok.json` / `expression_bad.json` | 正常 `EQ0001`、`EQ0002`（`answered`）与 `EQ0003`（`unverified`，带说明）；坏夹具 `EQ9001–EQ9004` 构造 `ref` 缺失、`steps` 不足/含未知步骤、缺结论等字段、红线词、未验证缺说明，另有一条 `ref=CQ9999` 不存在的条目（只供练习 `align_answers` 与挑战 1 校验，默认单阶段不报 `ref_not_found`） |

## 3. 口径

- 概念：必填字段齐全、`topic` 在七类内、无过度声称词 → 通过；`unverified` 须写 `unverified_note` 并记 `skip`；缺字段、topic 未知、过度声称、`unverified` 缺说明 → `fail`。
- 场景：必填字段齐全、`scenario_type` 在六类内、无过度声称词 → 通过；其余同理。
- 表达：必填字段齐全、`steps` 取五值、数量 ≥ 4 且含 `conclusion`/`mechanism`/`boundary`、无红线词/过度声称词 → 通过；缺字段、`ref` 缺失、`steps` 不足或未知、红线词、过度声称、`unverified` 缺说明 → `fail`；不评主观答案质量、不出分数。
- 状态汇总：`fail` > `ok_with_skip` > `skip` > `ok`。

## 4. 不适用与边界

不用于真实面试评分、招聘筛选、ATS 或就业结论；真实面试环节、在线评测与 ATS 只入章末 L3 地图并标“未验证”；不联网、不调用任何平台 API。
