"""C5 练习起点：4 个 TODO；tests/test_c05.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
"""

from __future__ import annotations

from typing import Any


def triage_symptom(symptom: str) -> str:
    """TODO 1：给一个线上症状返回“首查哪一段”。

    输入：`symptom` 取下列六值之一；输出：对应的首查段名。

    映射：
    - "missing_request_log" → "id_and_sampling"（统一 request_id/trace_id 与采样）
    - "trace_broken" → "propagation_and_parent"（上下文传播与 parent_span_id）
    - "metric_log_mismatch" → "clock_window_sampling"（时钟、时区、窗口边界与采样）
    - "alert_storm" → "rules_dedup_silence"（重复规则、无 for、去重/静默/抑制）
    - "alert_missed" → "threshold_window_observations"（阈值、窗口、标签与观测缺失）
    - "rollback_still_alerting" → "version_and_config"（版本与配置是否真正切回）

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_symptom")


def error_budget(record: dict[str, Any]) -> tuple[float, float]:
    """TODO 2：按 SLO 观测算 (预算消耗比例, 预算剩余比例)。

    输入：`record` 含 `target`（SLO 目标，0<target<1）、`total`（总事件数）、`bad`（坏事件数）。
    公式（与公共 alerts 口径一致）：
    允许失败率 = 1 − target
    坏事件占比 = bad ÷ total
    消耗比例 = 坏事件占比 ÷ 允许失败率
    剩余比例 = 1 − 消耗比例

    约定：缺键、total<=0 或 target 不在 (0,1) 时抛 ValueError；返回值保留 6 位小数。
    """
    raise NotImplementedError("TODO 2: error_budget")


def gate_blocks_release(bundle: dict[str, Any]) -> tuple[bool, list[str]]:
    """TODO 3：按门禁记录返回 (是否阻断发布, 阻断原因列表)。

    规则（与公共 gate 口径同源）：
    - `eval_gate.status` 必须为 "pass"，否则阻断；
    - `regression_gate.status` 必须为 "pass"（skip/missing/fail 一律阻断）；
    - 两个门禁的 `evidence_ref` 必须是非空字符串；
    - 满足以上返回 (False, [])；空字典返回 (True, [...]) 且原因非空。
    """
    raise NotImplementedError("TODO 3: gate_blocks_release")


def should_rollback_first(alert: dict[str, Any]) -> bool:
    """TODO 4：按现场条件判断“先回滚/降级止损”还是“先定位”。

    输入：`alert` 含三个布尔字段：
    - `impact_expanding`：影响是否仍在扩大；
    - `rollbackable_change`：是否有明确且可回滚的变更（最近发布、配置改动、降级版本）；
    - `clue_narrowing`：定位线索是否正在收窄。

    规则：影响仍在扩大或有可回滚变更 → 先回滚（True）；
    否则若定位线索正在收窄 → 先定位（False）；两者都没有时按“先定位”返回 False。
    约定：缺任一字段抛 ValueError；非布尔值抛 ValueError。
    """
    raise NotImplementedError("TODO 4: should_rollback_first")
