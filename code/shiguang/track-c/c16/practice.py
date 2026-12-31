"""C16 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip。

夹具是测试夹具/构造示例，不是数据集、不是题库、不是公司面经；
练习只验证函数行为，不产生业务读数。
"""

from __future__ import annotations


def concept_gaps(concepts: list[dict]) -> list[str]:
    """TODO 1：返回概念追问缺陷码列表（条目顺序、条目内固定顺序）。

    检查：
    - 缺 question_id/topic/question/one_line_conclusion/mechanism_example/training_landing/
      pitfall/boundary/source_ref → missing_<field>；
    - topic 不在七类（pretrain_data_mix/distributed_memory/finetune_alignment/
      inference_quantization/distill_repro/evaluation_benchmark/deploy_monitoring_compliance）
      → invalid_topic；
    - status 为 "unverified" 且 unverified_note 为空 → unverified_without_note。
    """
    raise NotImplementedError("TODO 1: concept_gaps")


def scenario_gaps(scenarios: list[dict]) -> list[str]:
    """TODO 2：返回业务场景题缺陷码列表。

    检查：缺 goal/constraints/metric_definition/baseline/guardrail/boundary → missing_<field>；
    scenario_type 不在六类（training_oom/alignment_regression/inference_metric_drop/
    repro_mismatch/data_contamination/compute_budget）→ invalid_scenario_type；
    status 为 "unverified" 且 unverified_note 为空 → unverified_without_note。
    """
    raise NotImplementedError("TODO 2: scenario_gaps")


def expression_gaps(answers: list[dict]) -> list[str]:
    """TODO 3：返回领域表达缺陷码列表。

    检查：缺 ref/conclusion/mechanism_or_evidence/limitation → missing_<field>；
    steps 少于 4 步 → too_few_steps；steps 含未知步骤 → unknown_step；
    steps 缺 conclusion/mechanism/boundary 任一 → missing_required_step:<step>；
    status 为 "unverified" 且 unverified_note 为空 → unverified_without_note。
    步骤枚举：clarify/conclusion/mechanism/training_landing/evidence/boundary。
    """
    raise NotImplementedError("TODO 3: expression_gaps")


def align_answers(concepts: list[dict], scenarios: list[dict], answers: list[dict]) -> list[str]:
    """TODO 4：返回回答引用未对齐的缺陷码列表，格式 "<answer_id>:<problem>"。

    检查：answer 的 ref 既不是 concepts 的 question_id、也不是 scenarios 的 scenario_id
    → orphan_ref；steps 未覆盖 conclusion/mechanism/boundary → missing_required_step；
    两者都中时两者都列出。
    """
    raise NotImplementedError("TODO 4: align_answers")


def combine_status(statuses: list[str]) -> str:
    """TODO 5：三阶段汇总状态。任一 fail → fail；否则任一 ok_with_skip → ok_with_skip；否则 ok。

    输入：非空列表，元素 ∈ {"ok","ok_with_skip","fail"}。
    输出：str。约定：空列表或未知状态抛 ValueError（练习约定；interview_c.py 的参考实现对空列表返回 ok、不校验未知状态，练习时按本约定写）。
    """
    raise NotImplementedError("TODO 5: combine_status")
