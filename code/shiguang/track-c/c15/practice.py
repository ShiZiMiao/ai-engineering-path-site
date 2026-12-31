"""C15 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；夹具是测试夹具，不是数据集；
练习只验证函数行为，不产生业务读数，也不是真实招聘结论、面试结果或录用结论。
"""

from __future__ import annotations


def bullet_gaps(bullets: list[dict]) -> list[str]:
    """TODO 1：返回条目缺陷码列表（按条目顺序、同一条目内按固定顺序）。

    检查：
    - 四件套缺失（baseline、metric_definition、window、evidence）→ missing_<field>；
    - evidence 非空但缺 artifact 或 locator → missing_artifact_or_locator；
    - role 含 "独立搭建团队"/"独立完成团队"/"负责整个项目" → role_overclaim；
    - status 为 "unverified" 且 unverified_note 为空 → unverified_without_note；
    - 不因缺区间判 fail（区间不是必填字段）。
    输入：条目字典列表；输出：缺陷码字符串列表（每条目每类缺陷至多一次）。
    """
    raise NotImplementedError("TODO 1: bullet_gaps")


def star_gaps(stars: list[dict]) -> list[str]:
    """TODO 2：返回 STAR 缺陷码列表。

    检查：缺 situation/task/action/result/limitation → missing_<field>；
    缺 evidence → missing_evidence；evidence 缺 artifact 或 locator → missing_artifact_or_locator；
    short_version_consistent 不为 True，或 short_conclusion 与 long_conclusion 不一致 →
    short_version_mismatch；不检查 Learning（learning 字段不参与）。
    """
    raise NotImplementedError("TODO 2: star_gaps")


def followup_gaps(followups: list[dict]) -> list[str]:
    """TODO 3：返回追问缺陷码列表。

    检查：category 不在九类（data_split/baseline/metric/offline_online/reproducibility/
    tradeoff_cost/launch_scope/compliance_privacy/failure_limit）→ invalid_category；
    缺 question/answer/limitation → missing_<field>；缺 evidence → missing_evidence；
    status 为 "unverified" 且 unverified_note 为空 → unverified_without_note。
    """
    raise NotImplementedError("TODO 3: followup_gaps")


def align_followups(bullets: list[dict], followups: list[dict]) -> list[str]:
    """TODO 4：返回追问与条目证据未对齐的缺陷码列表，格式 "<followup_id>:<problem>"。

    检查：followup 的 bullet_ref 不在 bullets 的 bullet_id 中 → orphan_bullet_ref；
    followup 的 evidence（artifact+locator）至少有一项与对应条目的 evidence 完全一致，否则
    → evidence_not_aligned。<artifact, locator> 按字符串精确比较。两者都中时两者都列出。
    """
    raise NotImplementedError("TODO 4: align_followups")


def combine_status(statuses: list[str]) -> str:
    """TODO 5：三阶段汇总状态。任一 fail → fail；否则任一 ok_with_skip → ok_with_skip；否则 ok。

    输入：非空列表，元素 ∈ {"ok","ok_with_skip","fail"}。
    输出：str。约定：空列表或未知状态抛 ValueError。
    """
    raise NotImplementedError("TODO 5: combine_status")
