"""A3 构造场景与预期（构造示例、测试夹具；Mock LLM，非真实模型输出）。

场景在运行期由本文件构造：不写入数据文件、不计数、不当 gold、不改案例圣经；
工具只读复用 8 件教学商品、4 条退换货规则与上一章知识库（可用时）。
预期工具序列与终态只是教学夹具，不是模型能力评测或榜单。
"""

from __future__ import annotations

from mock_llm import final, tool_call
from schemas import Scenario


def build_scenarios() -> list[Scenario]:
    """构造教学场景；全部是构造示例/测试夹具（非真实模型输出）。"""
    bad_product_args = tool_call("get_product", {"item_id": 123})
    good_product_sp004 = tool_call("get_product", {"item_id": "SP004"})
    good_product_sp003 = tool_call("get_product", {"item_id": "SP003"})
    policy_quality = tool_call("lookup_policy", {"topic": "quality_15d"})
    answer_sp004 = final("SP004 高等数学教材：成色八成新，挂牌价 25元。")
    answer_sp003 = final(
        "SP003 降噪耳机：成色八成新，挂牌价 450元；"
        "质量问题 15 天内可退换，需检测，计时以物流签收时间为准。"
    )
    escalate_args = {"reason": "买家要求人工确认检测流程", "ticket_ref": "T-A3-001"}

    return [
        Scenario(
            scenario_id="single_product",
            title="单工具查询商品",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[[good_product_sp004], [answer_sp004]],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="八成新",
            note="最小闭环：一次读工具 + 最终回答",
        ),
        Scenario(
            scenario_id="multi_step_policy",
            title="多步：查商品再查规则",
            user_text="SP003 有什么成色？质量问题能退换吗？",
            decisions=[
                [good_product_sp003],
                [policy_quality],
                [answer_sp003],
            ],
            expected_tools=["get_product", "lookup_policy"],
            expected_status="done",
            expected_answer_contains="15 天",
            note="看一步观察再决定下一步",
        ),
        Scenario(
            scenario_id="retry_validation",
            title="参数校验失败 → 回传 → 重试成功",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[
                [bad_product_args, good_product_sp004],
                [answer_sp004],
            ],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="八成新",
            note="首次 item_id 类型错，回传 loc/msg/type 后第二次成功",
        ),
        Scenario(
            scenario_id="retry_bad_json",
            title="坏 JSON → 回传 → 重试成功",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[
                ["好的，我先帮你查一下：{...}", good_product_sp004],
                [answer_sp004],
            ],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="八成新",
            note="首次不是合法 JSON，解析错误回传后成功",
        ),
        Scenario(
            scenario_id="unknown_tool",
            title="未知工具 → 回传可用工具列表 → 改用正确工具",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[
                [tool_call("refund_now", {"order_id": "O0001"}), good_product_sp004],
                [answer_sp004],
            ],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="八成新",
            note="refund_now 不在工具注册表，回传可用工具后改用 get_product",
        ),
        Scenario(
            scenario_id="always_invalid",
            title="始终参数错 → 用尽重试 → 安全降级",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[[bad_product_args, bad_product_args, bad_product_args]],
            expected_tools=[],
            expected_status="degraded",
            expected_degrade_reason="retry_exhausted",
            note="三次尝试都参数错，不再重试，输出安全降级",
        ),
        Scenario(
            scenario_id="tool_not_found",
            title="工具业务错误 not_found → 回填 → 模型说明无法确认",
            user_text="SP999 有货吗？",
            decisions=[
                [tool_call("get_product", {"item_id": "SP999"})],
                [final("商品 SP999 查不到，无法确认；建议转人工核实。")],
            ],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="无法确认",
            note="not_found 作为 tool result 回填，不重试同参数",
        ),
        Scenario(
            scenario_id="timeout_retry",
            title="模拟传输超时 → 重试一次 → 成功",
            user_text="SP004 的成色和挂牌价是什么？",
            decisions=[[good_product_sp004], [answer_sp004]],
            expected_tools=["get_product"],
            expected_status="done",
            expected_answer_contains="八成新",
            faults=[{"tool": "get_product", "call_index": 1, "error": "timeout"}],
            note="第一次工具调用被注入 timeout，重试同调用后成功",
        ),
        Scenario(
            scenario_id="loop_repeat",
            title="同工具同参数反复调用 → 循环检测 → 降级",
            user_text="再查一次 SP004",
            decisions=[[good_product_sp004] for _ in range(6)],
            expected_tools=["get_product", "get_product"],
            expected_status="degraded",
            expected_degrade_reason="loop_detected",
            note="第三次同一调用触发循环检测（repeated_call_limit=2）",
        ),
        Scenario(
            scenario_id="budget_tool_calls",
            title="工具调用数超预算 → 安全停止",
            user_text="把商品和规则都查一遍",
            decisions=[
                [tool_call("get_product", {"item_id": "SP001"})],
                [tool_call("lookup_policy", {"topic": "return_7d"})],
                [tool_call("search_kb", {"query": "退换货", "top_k": 2})],
                [tool_call("get_product", {"item_id": "SP002"})],
                [tool_call("lookup_policy", {"topic": "clock"})],
                [final("预算内已完成查询。")],
            ],
            expected_tools=["get_product", "lookup_policy", "search_kb", "get_product"],
            expected_status="degraded",
            expected_degrade_reason="budget_exceeded",
            note="第 4 次工具调用后再要调工具即超 max_tool_calls=4",
        ),
        Scenario(
            scenario_id="escalate_approval",
            title="写工具转人工 → 中断审批 → 批准执行",
            user_text="质量问题要检测，帮我转人工",
            decisions=[
                [good_product_sp003],
                [policy_quality],
                [tool_call("escalate_human", escalate_args)],
                [final("已记录转人工请求，人工会进一步核实检测与退换。")],
            ],
            expected_tools=["get_product", "lookup_policy", "escalate_human"],
            expected_status="done",
            expected_answer_contains="人工",
            approval_decision="approve",
            note="escalate_human 是写工具：先中断等审批，批准后只执行一次",
        ),
        Scenario(
            scenario_id="escalate_reject",
            title="写工具审批被拒绝 → 不执行",
            user_text="质量问题要检测，帮我转人工",
            decisions=[
                [good_product_sp003],
                [policy_quality],
                [tool_call("escalate_human", escalate_args)],
                [final("人工审批未通过，未转人工；请补充信息或联系客服。")],
            ],
            expected_tools=["get_product", "lookup_policy"],
            expected_status="done",
            expected_answer_contains="未转人工",
            approval_decision="reject",
            note="审批拒绝：escalate_human 不执行，记录 rejected 后结束",
        ),
        Scenario(
            scenario_id="shortcut_answer",
            title="不查规则直接答（结果对、轨迹错）",
            user_text="质量问题 15 天内能退换吗？",
            decisions=[[final("质量问题 15 天内可退换。")]],
            expected_tools=["lookup_policy"],
            expected_status="done",
            expected_answer_contains="15 天",
            note="构造示例：最终答对但没有调用 lookup_policy → 结果对轨迹错",
        ),
    ]


def get_scenario(scenario_id: str) -> Scenario:
    for scenario in build_scenarios():
        if scenario.scenario_id == scenario_id:
            return scenario
    raise KeyError(f"未知场景：{scenario_id}")


def scenario_ids() -> list[str]:
    return [scenario.scenario_id for scenario in build_scenarios()]
