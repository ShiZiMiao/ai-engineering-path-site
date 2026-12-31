"""A18 合成测试夹具生成器：事件流（XE…）、反馈（XF…）、卖家与曝光记录（XG…）。

全部为课程配套的合成测试夹具：固定内部 seed，ID 前缀泛化（`XE`/`XF`/`XG`/`XS`/`XD`），
不是平台真实埋点日志、真实用户反馈或增长读数；不登记案例圣经、不新增案例数据事实。
事件契约字段与 A17 的即时反馈字段语义对齐（可对照），但不复用 A17 夹具文件或路径。
`source=synthetic`、`license=教学示例`；阈值、SLA、切片下限、灰度比例与护栏阈值为示例参数。
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

GEN_SEED = 3081
LICENSE = "教学示例"
SOURCE = "synthetic"
BASE_TIME = 1_800_000_000

DRAFT_COUNT = 40
DECIDED_COUNT = 30
PUBLISHED_COUNT = 24
FEEDBACK_COUNT = 12
SELLER_COUNT = 60

EVENTS_PATH = Path(__file__).resolve().parent / "data" / "events.jsonl"
FEEDBACK_PATH = Path(__file__).resolve().parent / "data" / "feedback.jsonl"
SELLERS_PATH = Path(__file__).resolve().parent / "data" / "sellers.json"
EXPOSURES_PATH = Path(__file__).resolve().parent / "data" / "exposures.jsonl"
SUMMARY_PATH = Path(__file__).resolve().parent / "data" / "summary.json"

DATA_NOTICE = (
    "测试夹具，不是数据集、不是平台真实埋点日志/用户反馈/增长读数，不进入案例圣经；"
    "契约字段、阈值、SLA、切片下限、灰度比例与护栏阈值为教学示例参数，不是平台规则或 SLO"
)


def _seller_id(index: int) -> str:
    return f"XS{index:04d}"


def _draft_id(index: int) -> str:
    return f"XD{index:04d}"


def _segment_of(index: int) -> str:
    return "new" if index <= 20 else "returning"


def generate_sellers() -> list[dict[str, Any]]:
    """60 个教学卖家（XS0001–XS0060）：前 20 个 `new`，其余 `returning`。"""
    return [{"seller_id": _seller_id(i), "segment": _segment_of(i)} for i in range(1, SELLER_COUNT + 1)]


def generate_events(rng: random.Random) -> list[dict[str, Any]]:
    """94 条事件：40 条 draft_created、30 条 draft_decided、24 条 item_published。"""
    events: list[dict[str, Any]] = []
    seq = 0

    def next_id() -> str:
        nonlocal seq
        seq += 1
        return f"XE{seq:04d}"

    for i in range(1, DRAFT_COUNT + 1):
        seller_idx = (i - 1) % 12 + 1
        channel = "web" if i <= 6 else "app"
        event_time = BASE_TIME + i * 600
        event_id = next_id()
        suffix = event_id[2:]
        events.append(
            {
                "event_id": event_id,
                "event_name": "draft_created",
                "event_time": event_time,
                "processing_time": event_time + rng.randint(1, 20),
                "schema_version": "1.0",
                "seller_id": _seller_id(seller_idx),
                "draft_id": _draft_id(i),
                "channel": channel,
                "seller_segment": _segment_of(seller_idx),
                "request_id": f"req-a18-{suffix}",
                "trace_id": f"trace-a18-{suffix}",
            }
        )
    for i in range(1, DECIDED_COUNT + 1):
        seller_idx = (i - 1) % 12 + 1
        event_time = BASE_TIME + 40 * 600 + i * 600
        event_id = next_id()
        suffix = event_id[2:]
        events.append(
            {
                "event_id": event_id,
                "event_name": "draft_decided",
                "event_time": event_time,
                "processing_time": event_time + rng.randint(1, 20),
                "schema_version": "1.0",
                "seller_id": _seller_id(seller_idx),
                "draft_id": _draft_id(i),
                "decision": ("accept", "edit", "reject")[i % 3],
                "channel": "web",
                "seller_segment": _segment_of(seller_idx),
                "request_id": f"req-a18-{suffix}",
                "trace_id": f"trace-a18-{suffix}",
            }
        )
    for i in range(1, PUBLISHED_COUNT + 1):
        seller_idx = (i - 1) % 12 + 1
        event_time = BASE_TIME + 70 * 600 + i * 600
        event_id = next_id()
        suffix = event_id[2:]
        events.append(
            {
                "event_id": event_id,
                "event_name": "item_published",
                "event_time": event_time,
                "processing_time": event_time + rng.randint(1, 20),
                "schema_version": "1.0",
                "seller_id": _seller_id(seller_idx),
                "draft_id": _draft_id(i),
                "item_id": f"XI{i:04d}",
                "channel": "web",
                "seller_segment": _segment_of(seller_idx),
                "request_id": f"req-a18-{suffix}",
                "trace_id": f"trace-a18-{suffix}",
            }
        )
    return events


def generate_feedback() -> list[dict[str, Any]]:
    """12 条反馈（XF0001–XF0012）：覆盖 new/triaged/in_progress/resolved/closed/wont_fix/duplicate。"""
    statuses = [
        "closed",
        "closed",
        "closed",
        "closed",
        "in_progress",
        "triaged",
        "new",
        "wont_fix",
        "duplicate",
        "resolved",
        "in_progress",
        "new",
    ]
    severities = ["medium", "low", "high", "medium", "high", "medium", "high", "low", "low", "high", "low", "low"]
    categories = ("bug", "usability", "pricing", "trust", "other")
    channels = ("in_app_rating", "free_text", "ticket", "interview_summary")
    actions = (
        "add_regression_test",
        "doc_update",
        "add_eval_case",
        "retro_record",
        "none",
        "none",
        "none",
        "none",
        "none",
        "none",
        "none",
        "none",
    )
    records: list[dict[str, Any]] = []
    for i in range(1, FEEDBACK_COUNT + 1):
        status = statuses[i - 1]
        record: dict[str, Any] = {
            "feedback_id": f"XF{i:04d}",
            "channel": channels[(i - 1) % len(channels)],
            "category": categories[(i - 1) % len(categories)],
            "severity": severities[i - 1],
            "status": status,
            "owner": f"ops-{(i - 1) % 3 + 1:02d}",
            "created_at": BASE_TIME + i * 3600,
            "summary": f"教学反馈样例 {i:02d}（构造，不是真实用户原话）",
            "action": "none" if status not in ("closed", "resolved") else actions[i - 1],
        }
        if status == "wont_fix":
            record["reason"] = "教学构造：超出当前范围"
        if status == "duplicate":
            record["merged_into"] = "XF0001"
            record["reason"] = "教学构造：与 XF0001 重复"
        records.append(record)
    return records


def generate(out_dir: Path | None = None) -> dict[str, Any]:
    """生成事件、反馈、卖家与曝光夹具；返回 summary（不写真实平台数据）。"""
    import rollout

    target = Path(out_dir) if out_dir else Path(__file__).resolve().parent / "data"
    target.mkdir(parents=True, exist_ok=True)
    rng = random.Random(GEN_SEED)
    events = generate_events(rng)
    feedback = generate_feedback()
    sellers = generate_sellers()

    stage_one = rollout.STAGES[0]
    exposures = rollout.build_exposures(sellers, "a18-v0.2", stage_one, BASE_TIME + 80 * 3600)

    events_path = target / "events.jsonl"
    events_path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    feedback_path = target / "feedback.jsonl"
    feedback_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in feedback), encoding="utf-8")
    sellers_path = target / "sellers.json"
    sellers_path.write_text(json.dumps(sellers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    exposures_path = target / "exposures.jsonl"
    exposures_path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in exposures), encoding="utf-8")

    summary = {
        "gen_seed": GEN_SEED,
        "contract_version": "1.0",
        "event_count": len(events),
        "event_counts": {
            "draft_created": DRAFT_COUNT,
            "draft_decided": DECIDED_COUNT,
            "item_published": PUBLISHED_COUNT,
        },
        "feedback_count": len(feedback),
        "seller_count": len(sellers),
        "exposure_count": len(exposures),
        "license": LICENSE,
        "source": SOURCE,
        "note": DATA_NOTICE,
    }
    summary_path = target / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary
