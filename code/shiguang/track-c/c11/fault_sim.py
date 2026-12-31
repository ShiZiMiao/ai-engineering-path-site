"""C11 toy 容错 / checkpoint 模拟器：按离散事件推进训练时钟，注入故障并模拟恢复。

模型口径：
- 每步耗时 step_time_s；每 checkpoint_interval_steps 步保存一次（最后一步不保存）；
- 同步 checkpoint 阻塞训练（计入 save_overhead_s）；异步 checkpoint 后台写（计入 background_io_s），
  训练继续，但故障时只有 finish_s <= 故障时刻的存档才算完整可用；
- 故障在完成该步后发生：先记录故障时刻 fault_time，再停机 downtime_s；恢复按 fault_time 时已完成的存档选择
  （步数 <= 当前步且 finish <= fault_time），丢失步数 = 当前步 − 恢复步，重算这些步；每恢复一次计 resume_time_s；
- 重算期间仍按相同间隔保存（与正常训练一致）。
全部为 toy 模拟（model_kind=toy_checkpoint_simulator）；不是真实存储或集群。
"""

from __future__ import annotations

import json
from pathlib import Path

REQUIRED_STATE_ITEMS = (
    "model",
    "optimizer",
    "scheduler",
    "rng",
    "dataloader_position",
    "step",
    "config_version",
    "shard_metadata",
)

ASSUMPTIONS = [
    "toy 离散事件模拟：步数 × step_time_s 推进时钟；不模拟真实存储带宽、网络与框架细节。",
    "最后一步（step == total_steps）完成后不保存 checkpoint；其余 step % interval == 0 保存。",
    "同步 checkpoint 阻塞训练；异步 checkpoint 在后台 finish = start + save_time 完成，训练不停。",
    "故障发生在完成该步之后（若该步有同步保存，保存先完成）；恢复只选步数 <= 当前步且 finish <= 故障时刻的最近存档。",
    "恢复代价 = downtime_s + resume_time_s + 重算丢失步数 × step_time_s；重算期间按相同间隔继续保存。",
    "retain_count 只作为配置字段检查（>=1），本 toy 不模拟旧存档淘汰。",
    "seed 为显式参数；本模型确定性推进，同 seed 可复现。",
]
UNVERIFIED = [
    "真实存储系统的原子写、校验和与远程对象存储恢复行为（未验证）。",
    "真实框架（DeepSpeed / FSDP / Megatron-LM）的异步 checkpoint 一致性与恢复（未验证）。",
]


def _require_int(value, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _require_number(value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    return out


def validate_config(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in (
        "total_steps",
        "step_time_s",
        "checkpoint_interval_steps",
        "checkpoint_save_time_s",
        "async_checkpoint",
        "resume_time_s",
        "retain_count",
        "seed",
        "state_items",
    ):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    total_steps = _require_int(cfg["total_steps"], "total_steps")
    step_time = _require_number(cfg["step_time_s"], "step_time_s", exclusive_min=0)
    interval = _require_int(cfg["checkpoint_interval_steps"], "checkpoint_interval_steps")
    save_time = _require_number(cfg["checkpoint_save_time_s"], "checkpoint_save_time_s", minimum=0)
    async_flag = cfg["async_checkpoint"]
    if not isinstance(async_flag, bool):
        raise ValueError("async_checkpoint must be a bool")
    resume_time = _require_number(cfg["resume_time_s"], "resume_time_s", minimum=0)
    retain_count = _require_int(cfg["retain_count"], "retain_count")
    seed = cfg["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an int")
    items = cfg["state_items"]
    if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
        raise ValueError("state_items must be a list of strings")
    return {
        "total_steps": total_steps,
        "step_time_s": step_time,
        "checkpoint_interval_steps": interval,
        "checkpoint_save_time_s": save_time,
        "async_checkpoint": async_flag,
        "resume_time_s": resume_time,
        "retain_count": retain_count,
        "seed": seed,
        "state_items": list(items),
    }


def load_faults(path: str, total_steps: int) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "faults" not in data:
        raise ValueError("faults file must contain a 'faults' list")
    faults = data["faults"]
    if not isinstance(faults, list):
        raise ValueError("faults must be a list")
    out: list[dict] = []
    seen: set[int] = set()
    for i, item in enumerate(faults):
        if not isinstance(item, dict):
            raise ValueError(f"faults[{i}] must be an object")
        for key in ("step", "downtime_s"):
            if key not in item:
                raise ValueError(f"missing faults[{i}].{key}")
        step = _require_int(item["step"], f"faults[{i}].step")
        if step > total_steps:
            raise ValueError(f"faults[{i}].step exceeds total_steps ({total_steps})")
        downtime = _require_number(item["downtime_s"], f"faults[{i}].downtime_s", minimum=0)
        if step in seen:
            raise ValueError(f"duplicate fault step: {step}")
        seen.add(step)
        out.append({"step": step, "downtime_s": downtime})
    return sorted(out, key=lambda f: f["step"])


def _simulate(v: dict, faults: list[dict]) -> dict:
    total_steps = v["total_steps"]
    step_time = v["step_time_s"]
    interval = v["checkpoint_interval_steps"]
    save_time = v["checkpoint_save_time_s"]
    async_flag = v["async_checkpoint"]
    resume_time = v["resume_time_s"]

    t = 0.0
    step = 0
    fault_used = [False] * len(faults)
    save_events: list[dict] = []
    fault_events: list[dict] = []
    lost_steps = 0
    recompute_steps = 0
    resume_events = 0
    downtime_total = 0.0
    resume_total = 0.0
    save_overhead = 0.0
    background_io = 0.0
    guard = 0

    def latest_complete(step_limit: int, now: float) -> int:
        best = 0
        for ev in save_events:
            if ev["step"] <= step_limit and ev["finish_raw"] <= now + 1e-9 and ev["step"] > best:
                best = ev["step"]
        return best

    while step < total_steps:
        guard += 1
        if guard > 1_000_000:
            raise RuntimeError("checkpoint simulation guard exceeded")
        step += 1
        t += step_time
        if step % interval == 0 and step < total_steps:
            ev = {
                "step": step,
                "start_s": round(t, 4),
                "finish_s": round(t + save_time, 4),
                "async": async_flag,
                "finish_raw": t + save_time,
            }
            save_events.append(ev)
            if async_flag:
                background_io += save_time
            else:
                t += save_time
                save_overhead += save_time
        for idx, fault in enumerate(faults):
            if not fault_used[idx] and fault["step"] == step:
                fault_used[idx] = True
                fault_time = t
                t += fault["downtime_s"]
                downtime_total += fault["downtime_s"]
                restored = latest_complete(step, fault_time)
                lost = step - restored
                lost_steps += lost
                recompute_steps += lost
                resume_events += 1
                t += resume_time
                resume_total += resume_time
                fault_events.append(
                    {
                        "step": step,
                        "time_s": round(fault_time, 4),
                        "downtime_s": fault["downtime_s"],
                        "restored_step": restored,
                        "lost_steps": lost,
                    }
                )
                step = restored
                break

    completed = sum(1 for ev in save_events if ev["finish_raw"] <= t + 1e-9)
    clean_save_events = [
        {"step": ev["step"], "start_s": ev["start_s"], "finish_s": ev["finish_s"], "async": ev["async"]}
        for ev in save_events
    ]
    return {
        "checkpoints_completed": completed,
        "save_overhead_s": round(save_overhead, 4),
        "background_io_s": round(background_io, 4),
        "faults_handled": len(faults),
        "resume_events": resume_events,
        "lost_steps": lost_steps,
        "recompute_steps": recompute_steps,
        "downtime_s": round(downtime_total, 4),
        "resume_time_s": round(resume_total, 4),
        "recovery_time_s": round(downtime_total + resume_total, 4),
        "total_time_s": round(t, 4),
        "effective_step_time_s": round(t / total_steps, 4),
        "save_events": clean_save_events,
        "fault_events": fault_events,
    }


def run(cfg, faults_path: str, scan_intervals: list[int] | None = None) -> dict:
    v = validate_config(cfg)
    faults = load_faults(faults_path, v["total_steps"])
    missing = [item for item in REQUIRED_STATE_ITEMS if item not in v["state_items"]]
    failed = [f"missing_state_item:{item}" for item in missing]
    sim = _simulate(v, faults)
    payload = {
        "status": "ok" if not failed else "fail",
        "model_kind": "toy_checkpoint_simulator",
        "not_real_cluster": True,
        "checkpoint_interval_steps": v["checkpoint_interval_steps"],
        "async_checkpoint": v["async_checkpoint"],
        "retain_count": v["retain_count"],
        "seed": v["seed"],
        **sim,
        "estimated": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": [],
    }
    if scan_intervals is not None:
        if not isinstance(scan_intervals, list) or not scan_intervals:
            raise ValueError("scan_intervals must be a non-empty list of positive ints")
        scan_out = []
        for interval in scan_intervals:
            iv = _require_int(interval, "scan_intervals[]")
            v_scan = dict(v)
            v_scan["checkpoint_interval_steps"] = iv
            sim_scan = _simulate(v_scan, faults)
            scan_out.append(
                {
                    "interval": iv,
                    "total_time_s": sim_scan["total_time_s"],
                    "save_overhead_s": sim_scan["save_overhead_s"],
                    "background_io_s": sim_scan["background_io_s"],
                    "lost_steps": sim_scan["lost_steps"],
                    "checkpoints_completed": sim_scan["checkpoints_completed"],
                }
            )
        payload["scan"] = scan_out
    return payload
