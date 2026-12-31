"""A18 增长侧分阶段灰度与护栏决策（离线教学）。

分工：A17 管版本发布可控（发布门、版本指针、特性开关、确定性分桶、回滚实现与审计链）；
A18 管增长侧放量与护栏决策（多阶段、人群分段、曝光记录、放量决策固定顺序、数据质量 double-check）。
本模块不 import A17、不实现发布门与哈希链、不重跑 A17 脚本；回滚只沿用
“关开关、切版本指针、追加审计事件、写复盘记录”口径并只读字段。
确定性分桶命名空间为 `a18:`，与 A17 的 `a17:` 区分；阈值、比例与分段都是夹具示例参数，
不是平台 SLO、真实政策或 A/B 实验；分阶段灰度不是 A/B 实验（回链基础册第 25 章、B9/B10）。
"""

from __future__ import annotations

import hashlib
from typing import Any

GUARDRAIL_KEYS = ("error_rate", "negative_feedback_rate", "p95_ms", "cost_per_1000", "reject_rate")
SEGMENTS = ("all", "new", "returning")

# 教学阶段示例：stage_1 10% 全量 → stage_2 30% 只放新卖家 → stage_3 100%
STAGES: list[dict[str, Any]] = [
    {"stage": "stage_1", "percent": 10, "segment": "all"},
    {"stage": "stage_2", "percent": 30, "segment": "new"},
    {"stage": "stage_3", "percent": 100, "segment": "all"},
]
NEXT_STAGE = {"stage_1": "stage_2", "stage_2": "stage_3", "stage_3": None}

DEFAULT_THRESHOLDS: dict[str, float] = {
    "error_rate": 0.02,
    "negative_feedback_rate": 0.10,
    "p95_ms": 1500,
    "cost_per_1000": 5.0,
    "reject_rate": 0.35,
}

EXAMPLE_NOTICE = (
    "测试夹具，不是数据集；阈值、比例与分段为示例参数，不是平台 SLO 或政策；分阶段灰度不是 A/B 实验，不产出增长结论"
)


def bucket_of(version: str, seller_id: str) -> int:
    """确定性分桶：sha256("a18:" + version + ":" + seller_id) 前 8 位十六进制 mod 100。

    同一卖家同一版本结果永远相同；换版本重新洗牌；命名空间 `a18:` 与 A17 区分。
    """
    digest = hashlib.sha256(f"a18:{version}:{seller_id}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def in_stage(seller: dict[str, Any], version: str, stage: dict[str, Any]) -> bool:
    """卖家是否进入该阶段：先看分段条件，再按确定性分桶看 `bucket < percent`。"""
    segment = stage.get("segment", "all")
    if segment != "all" and seller.get("segment") != segment:
        return False
    percent = int(stage.get("percent", 0))
    if percent >= 100:
        return True
    return bucket_of(version, str(seller.get("seller_id", ""))) < percent


def build_exposures(
    sellers: list[dict[str, Any]],
    version: str,
    stage: dict[str, Any],
    exposure_time: int,
) -> list[dict[str, Any]]:
    """生成曝光记录：进入该阶段才记；无曝光记录不算分母。"""
    exposures: list[dict[str, Any]] = []
    index = 0
    for seller in sellers:
        if not in_stage(seller, version, stage):
            continue
        index += 1
        seller_id = str(seller.get("seller_id", ""))
        exposures.append(
            {
                "exposure_id": f"XG{index:04d}",
                "rule": f"a18:{version}:{stage.get('stage')}",
                "stage": stage.get("stage"),
                "segment": stage.get("segment", "all"),
                "version": version,
                "seller_id": seller_id,
                "exposure_time": exposure_time,
                "request_id": f"req-a18-{stage.get('stage')}-{index:04d}",
                "trace_id": f"trace-a18-{index:04d}",
            }
        )
    return exposures


def summarize_exposures(exposures: list[dict[str, Any]], total_sellers: int) -> dict[str, Any]:
    """曝光汇总：分母只来自曝光记录；没有曝光时比例返回 None（不是 0）。"""
    exposed_ids = {e.get("seller_id") for e in exposures if e.get("seller_id")}
    exposed_count = len(exposed_ids)
    share = round(exposed_count / total_sellers, 4) if exposed_ids and total_sellers > 0 else None
    by_segment: dict[str, int] = {}
    for exposure in exposures:
        segment = str(exposure.get("segment", "all"))
        by_segment[segment] = by_segment.get(segment, 0) + 1
    return {
        "exposed_unique_sellers": exposed_count,
        "total_sellers": total_sellers,
        "exposed_share": share,
        "exposure_records": len(exposures),
        "by_segment": dict(sorted(by_segment.items())),
        "note": "无曝光记录时比例返回 None；曝光记录定义增长侧分母",
    }


def _breached(guardrail_obs: dict[str, Any], thresholds: dict[str, float]) -> tuple[list[str], list[str]]:
    """返回 (越线护栏键列表, 缺失/非法键列表)，键序与 GUARDRAIL_KEYS 一致。"""
    breached: list[str] = []
    invalid: list[str] = []
    for key in GUARDRAIL_KEYS:
        value = guardrail_obs.get(key)
        limit = thresholds.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isinstance(limit, (int, float)):
            invalid.append(key)
            continue
        if value > limit:
            breached.append(key)
    return breached, invalid


def rollout_decision(
    quality_ok: bool,
    guardrail_obs: dict[str, Any] | None,
    thresholds: dict[str, float] | None,
    primary_ok: bool | None,
) -> tuple[str, list[str]]:
    """放量决策固定顺序：数据质量 → 护栏 → 主指标，返回 (`expand`/`hold`/`rollback`, 原因码列表)。

    规则（按顺序，命中即止）：
    1. `quality_ok` 为假 → ("hold", ["data_quality_issue"])；
    2. 护栏观测缺失或非数值 → ("hold", ["missing_guardrail_observation"] + [f"missing:{key}" ...])；
    3. 任一护栏 `observed > threshold` → ("rollback", ["guardrail_breached:<按键序>"...])；
    4. `primary_ok is False` → ("hold", ["primary_metric_below_target"])；
    5. `primary_ok is None` → ("hold", ["insufficient_sample"])；
    6. 否则 → ("expand", [])。
    """
    if not quality_ok:
        return "hold", ["data_quality_issue"]

    active_thresholds = dict(DEFAULT_THRESHOLDS)
    if thresholds:
        active_thresholds.update(thresholds)
    breached, invalid = _breached(guardrail_obs or {}, active_thresholds)
    if invalid:
        return "hold", ["missing_guardrail_observation"] + [f"missing:{key}" for key in invalid]
    if breached:
        return "rollback", [f"guardrail_breached:{key}" for key in breached]

    if primary_ok is False:
        return "hold", ["primary_metric_below_target"]
    if primary_ok is None:
        return "hold", ["insufficient_sample"]
    return "expand", []


def next_stage_name(stage_name: str) -> str | None:
    """当前阶段通过决策后的下一阶段名；`stage_3` 之后为 None（不再扩量）。"""
    return NEXT_STAGE.get(stage_name)


def stage_by_name(name: str) -> dict[str, Any] | None:
    """按阶段名查阶段配置；未知阶段返回 None。"""
    for stage in STAGES:
        if stage["stage"] == name:
            return stage
    return None


def rollback_record(
    decision: str,
    stage: dict[str, Any],
    version: str,
    previous_version: str,
    reasons: list[str],
    request_id: str = "req-a18-rollout",
    trace_id: str = "trace-a18-rollout",
) -> dict[str, Any]:
    """生成回滚记录字段（只沿用口径、只读字段；不实现发布门与哈希链）。

    返回记录字段：开关（关）、版本指针（切回上一版本）、审计事件、复盘记录。
    只在 `decision == "rollback"` 时给 `action="rollback"`；`hold` 时给 `action="hold"` 不动版本指针。
    """
    is_rollback = decision == "rollback"
    is_expand = decision == "expand"
    action = decision
    after_pointer = previous_version if is_rollback else version
    toggle = "off" if is_rollback else ("on" if is_expand else "unchanged")
    follow_up = {
        "rollback": "写复盘记录并回到埋点契约与口径复核",
        "hold": "先查数据质量或等待样本后再判",
        "expand": "按下一阶段继续分阶段放量并持续记录曝光",
    }.get(decision, "人工确认")
    return {
        "decision": decision,
        "action": action,
        "stage": stage.get("stage"),
        "version": version,
        "toggle": toggle,
        "version_pointer": {"active_after": after_pointer, "previous_active": version},
        "reasons": reasons,
        "audit_event": {
            "action": action,
            "object": "rollout:" + str(stage.get("stage")),
            "before": {"active_version": version, "toggle": "on"},
            "after": {"active_version": after_pointer, "toggle": toggle},
            "reason": ";".join(reasons) if reasons else "no_blocker",
            "request_id": request_id,
            "trace_id": trace_id,
        },
        "retro_record": {
            "stage": stage.get("stage"),
            "version": version,
            "decision": decision,
            "reasons": reasons,
            "follow_up": follow_up,
        },
        "note": "只读口径与字段：回滚实现与审计链归 A17，本模块不实现发布门与哈希链",
        "example_notice": EXAMPLE_NOTICE,
    }
