"""C11 toy 多机多卡调度器：队列、gang 分配、机架拓扑匹配、优先级抢占与 checkpoint 联动。

模型口径（toy_gang_scheduler，not_real_cluster=true）：
- 集群 = nodes 个节点，每节点 gpus_per_node 张卡；按 nodes_per_rack 个节点一组分机架；
- 作业按 submit_time 到达，需求 nodes × gpus_per_node、duration、priority（整数，越大越高）；
- gang 语义：作业要么一次性拿到全部 nodes 个节点，要么整单等待（不部分分配）；
- 拓扑：作业 nodes <= nodes_per_rack 时优先在同一机架内分配；放不下才跨机架并计 cross_rack；
- 抢占：高优先级作业需要节点而空闲不足时，可抢占优先级严格更低且 preemptible 的运行中作业；
  被抢占作业若 supports_checkpoint=true，保留剩余时长、重新开始时额外付出 checkpoint_overhead_time
  （计 preemptions / resumes）；否则进度清零、按完整时长重排（计 lost_progress_jobs）；
- 同一时刻先处理完成、再按优先级（相同则提交顺序）调度；无随机成分。
- wait_time 只算首次启动等待（first_start − submit_time），不含被抢占后的等待；被抢占后的等待另计 preempt_wait_time；
- makespan = 最晚完成时刻 − 最早提交时刻（runnable 作业集合）。
不是真实调度系统；集群拓扑、排队与抢占行为均未验证。
"""

from __future__ import annotations

ASSUMPTIONS = [
    "toy 离散时间调度：只在作业到达/完成时刻推进；时长单位为 time_unit（构造示例）。",
    "节点按 rack 编号分组：rack_of(node) = node // nodes_per_rack；作业优先整组放在同一机架。",
    "gang：作业必须一次性拿到全部 nodes 个节点；不部分分配，gang_violations 记录违反次数（正常应为 0）。",
    "抢占只发生在高优先级作业需要节点、且存在优先级严格更低的可抢占运行作业时；被抢占作业回队列。",
    "被抢占且 supports_checkpoint=true 的作业保留剩余时长，重新开始时额外付出 checkpoint_overhead_time；"
    "不支持的作业进度清零、按完整时长重排并计入 lost_progress_jobs。",
    "优先级相同按提交顺序（submit_time、job_id）先进先出；无随机成分。",
    "wait_time = 首次启动等待 first_start − submit_time（不含被抢占后的等待）；"
    "preempt_wait_time 累计被抢占到恢复之间的等待；total_wait_time = wait_time + preempt_wait_time。",
    "makespan = 最晚完成时刻 − 最早提交时刻（runnable 作业集合），不是最晚完成时刻本身。",
]
UNVERIFIED = [
    "真实调度系统（Slurm / Kubernetes / Ray 等）的 gang 实现、抢占语义与排队行为（未验证）。",
    "真实集群的拓扑感知与作业排队时长（未验证）。",
]


def _int(value, name: str, *, minimum: int | None = None, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def _num(value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None) -> float:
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
    for key in ("nodes", "gpus_per_node", "nodes_per_rack", "time_unit", "jobs", "checkpoint_overhead_time"):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    nodes = _int(cfg["nodes"], "nodes", minimum=1)
    gpus_per_node = _int(cfg["gpus_per_node"], "gpus_per_node", minimum=1)
    nodes_per_rack = _int(cfg["nodes_per_rack"], "nodes_per_rack", minimum=1)
    if nodes_per_rack > nodes:
        raise ValueError("nodes_per_rack must be <= nodes")
    time_unit = cfg["time_unit"]
    if not isinstance(time_unit, str) or not time_unit:
        raise ValueError("time_unit must be a non-empty string")
    ckpt = _num(cfg["checkpoint_overhead_time"], "checkpoint_overhead_time", minimum=0)
    jobs_raw = cfg["jobs"]
    if not isinstance(jobs_raw, list) or not jobs_raw:
        raise ValueError("jobs must be a non-empty list")
    jobs: list[dict] = []
    seen: set[str] = set()
    for i, job in enumerate(jobs_raw):
        if not isinstance(job, dict):
            raise ValueError(f"jobs[{i}] must be an object")
        for key in (
            "job_id",
            "nodes",
            "gpus_per_node",
            "duration",
            "priority",
            "submit_time",
            "preemptible",
            "supports_checkpoint",
            "requires_gang",
        ):
            if key not in job:
                raise ValueError(f"missing jobs[{i}].{key}")
        job_id = job["job_id"]
        if not isinstance(job_id, str) or not job_id:
            raise ValueError(f"jobs[{i}].job_id must be a non-empty string")
        if job_id in seen:
            raise ValueError(f"duplicate job_id: {job_id}")
        seen.add(job_id)
        for flag in ("preemptible", "supports_checkpoint", "requires_gang"):
            if not isinstance(job[flag], bool):
                raise ValueError(f"jobs[{i}].{flag} must be a bool")
        jobs.append(
            {
                "job_id": job_id,
                "nodes": _int(job["nodes"], f"jobs[{i}].nodes", minimum=1),
                "gpus_per_node": _int(job["gpus_per_node"], f"jobs[{i}].gpus_per_node", minimum=1),
                "duration": _num(job["duration"], f"jobs[{i}].duration", exclusive_min=0),
                "priority": _int(job["priority"], f"jobs[{i}].priority", minimum=1, maximum=10),
                "submit_time": _num(job["submit_time"], f"jobs[{i}].submit_time", minimum=0),
                "preemptible": job["preemptible"],
                "supports_checkpoint": job["supports_checkpoint"],
                "requires_gang": job["requires_gang"],
            }
        )
    return {
        "nodes": nodes,
        "gpus_per_node": gpus_per_node,
        "nodes_per_rack": nodes_per_rack,
        "time_unit": time_unit,
        "jobs": jobs,
        "checkpoint_overhead_time": ckpt,
    }


def _pick_nodes(free: set[int], need: int, nodes_per_rack: int) -> tuple[list[int], int]:
    """优先在单机架内取 need 个节点；否则跨机架取，返回 (节点列表, 跨机架数)。"""
    by_rack: dict[int, list[int]] = {}
    for node in sorted(free):
        by_rack.setdefault(node // nodes_per_rack, []).append(node)
    for rack in sorted(by_rack):
        if len(by_rack[rack]) >= need:
            return by_rack[rack][:need], 0
    picked = sorted(free)[:need]
    racks = {n // nodes_per_rack for n in picked}
    return picked, len(racks) - 1


def _simulate(v: dict, failed: list[str], violations: list[str]) -> dict:
    nodes = v["nodes"]
    gpus_per_node = v["gpus_per_node"]
    nodes_per_rack = v["nodes_per_rack"]
    ckpt = v["checkpoint_overhead_time"]
    jobs = v["jobs"]

    state: dict[str, dict] = {}
    for job in jobs:
        state[job["job_id"]] = {
            "job": job,
            "remaining": job["duration"],
            "started_once": False,
            "first_start": None,
            "finish_time": None,
            "allocation": [],
            "preempted": 0,
            "resumed": 0,
            "lost_progress": 0,
            "preempt_wait": 0.0,
            "preempt_start": None,
        }
    runnable = [j["job_id"] for j in jobs if j["nodes"] <= nodes and j["gpus_per_node"] <= gpus_per_node]
    runnable_set = set(runnable)

    free_nodes = set(range(nodes))
    running: list[str] = []
    waiting: list[str] = list(runnable)
    done: set[str] = set()
    now = min([j["submit_time"] for j in jobs if j["job_id"] in runnable_set], default=0.0)
    preemptions = 0
    resumes = 0
    lost_progress_jobs = 0
    overhead_total = 0.0
    cross_rack_total = 0
    events: list[dict] = []
    guard = 0

    def key(jid: str) -> tuple:
        j = state[jid]["job"]
        return (-j["priority"], j["submit_time"], j["job_id"])

    def release(jid: str) -> None:
        for n in state[jid]["allocation"]:
            free_nodes.add(n)
        state[jid]["allocation"] = []
        state[jid]["finish_time"] = None

    while len(done) < len(runnable):
        guard += 1
        if guard > 100_000:
            raise RuntimeError("schedule simulation guard exceeded")
        finished = [
            jid for jid in running if state[jid]["finish_time"] is not None and state[jid]["finish_time"] <= now + 1e-9
        ]
        for jid in finished:
            release(jid)
            running.remove(jid)
            done.add(jid)
            state[jid]["finish_time"] = now
            events.append({"time": round(now, 4), "event": "finish", "job_id": jid})

        for jid in sorted([w for w in waiting if state[w]["job"]["submit_time"] <= now + 1e-9], key=key):
            st = state[jid]
            job = st["job"]
            if len(free_nodes) < job["nodes"]:
                victims = sorted(
                    [
                        rid
                        for rid in running
                        if state[rid]["job"]["preemptible"] and state[rid]["job"]["priority"] < job["priority"]
                    ],
                    key=lambda rid: (state[rid]["job"]["priority"], -(state[rid]["first_start"] or 0.0), rid),
                )
                freed = len(free_nodes)
                chosen: list[str] = []
                for rid in victims:
                    if freed >= job["nodes"]:
                        break
                    chosen.append(rid)
                    freed += state[rid]["job"]["nodes"]
                if not chosen or freed < job["nodes"]:
                    continue
                for rid in chosen:
                    rst = state[rid]
                    rjob = rst["job"]
                    remaining = max(0.0, (rst["finish_time"] or now) - now)
                    release(rid)
                    running.remove(rid)
                    rst["preempted"] += 1
                    preemptions += 1
                    rst["preempt_start"] = now
                    if rjob["supports_checkpoint"]:
                        rst["remaining"] = remaining
                        events.append({"time": round(now, 4), "event": "preempt_checkpoint", "job_id": rid})
                    else:
                        rst["remaining"] = rjob["duration"]
                        rst["lost_progress"] += 1
                        lost_progress_jobs += 1
                        events.append({"time": round(now, 4), "event": "preempt_lost_progress", "job_id": rid})
                    waiting.append(rid)
            if len(free_nodes) < job["nodes"]:
                continue
            picked, cross = _pick_nodes(free_nodes, job["nodes"], nodes_per_rack)
            for n in picked:
                free_nodes.discard(n)
            st["allocation"] = picked
            if not st["started_once"]:
                st["first_start"] = now
                st["started_once"] = True
                events.append({"time": round(now, 4), "event": "start", "job_id": jid})
                st["finish_time"] = now + st["remaining"]
            else:
                st["resumed"] += 1
                resumes += 1
                if st["preempt_start"] is not None:
                    st["preempt_wait"] += now - st["preempt_start"]
                    st["preempt_start"] = None
                if job["supports_checkpoint"]:
                    overhead_total += ckpt
                    st["finish_time"] = now + st["remaining"] + ckpt
                else:
                    st["finish_time"] = now + st["remaining"]
                events.append({"time": round(now, 4), "event": "resume", "job_id": jid})
            cross_rack_total += cross
            running.append(jid)
            waiting.remove(jid)

        candidates: list[float] = []
        for jid in running:
            ft = state[jid]["finish_time"]
            if ft is not None and ft > now + 1e-9:
                candidates.append(ft)
        for jid in waiting:
            stj = state[jid]["job"]["submit_time"]
            if stj > now + 1e-9:
                candidates.append(stj)
        if not candidates:
            break
        now = min(candidates)

    jobs_out = []
    wait_times: list[float | None] = []
    for job in jobs:
        st = state[job["job_id"]]
        if job["job_id"] not in runnable_set:
            jobs_out.append(
                {
                    "job_id": job["job_id"],
                    "priority": job["priority"],
                    "preemptible": job["preemptible"],
                    "supports_checkpoint": job["supports_checkpoint"],
                    "submit_time": job["submit_time"],
                    "start_time": None,
                    "finish_time": None,
                    "wait_time": None,
                    "preempt_wait_time": 0.0,
                    "total_wait_time": None,
                    "preempted": 0,
                    "resumed": 0,
                    "lost_progress": 0,
                    "allocation": [],
                }
            )
            continue
        start = st["first_start"]
        finish = st["finish_time"]
        wait = (start - job["submit_time"]) if start is not None else None
        preempt_wait = st["preempt_wait"]
        total_wait = (wait + preempt_wait) if wait is not None else None
        wait_times.append(round(wait, 4) if wait is not None else None)
        jobs_out.append(
            {
                "job_id": job["job_id"],
                "priority": job["priority"],
                "preemptible": job["preemptible"],
                "supports_checkpoint": job["supports_checkpoint"],
                "submit_time": job["submit_time"],
                "start_time": start,
                "finish_time": finish,
                "wait_time": round(wait, 4) if wait is not None else None,
                "preempt_wait_time": round(preempt_wait, 4),
                "total_wait_time": round(total_wait, 4) if total_wait is not None else None,
                "preempted": st["preempted"],
                "resumed": st["resumed"],
                "lost_progress": st["lost_progress"],
                "allocation": st["allocation"],
            }
        )
    runnable_out = [j for j in jobs_out if j["finish_time"] is not None]
    if runnable_out:
        earliest_submit = min(j["submit_time"] for j in runnable_out)
        latest_finish = max(j["finish_time"] for j in runnable_out)
        makespan = latest_finish - earliest_submit
    else:
        makespan = 0.0
    status = "fail" if (failed or violations) else "ok"
    frag = (
        f"集群 {nodes} 节点 / 每节点 {gpus_per_node} 卡 / 每机架 {nodes_per_rack} 节点；"
        f"被抢占 {preemptions} 次；跨机架分配 {cross_rack_total} 次；"
        f"checkpoint 额外耗时 {round(overhead_total, 4)}"
    )
    return {
        "status": status,
        "model_kind": "toy_gang_scheduler",
        "not_real_cluster": True,
        "time_unit": v["time_unit"],
        "makespan": round(float(makespan), 4),
        "wait_times": wait_times,
        "jobs": jobs_out,
        "preemptions": preemptions,
        "resumes": resumes,
        "lost_progress_jobs": lost_progress_jobs,
        "gang_violations": violations,
        "cross_rack_allocations": cross_rack_total,
        "preempt_checkpoint_overhead": round(overhead_total, 4),
        "fragmentation_note": frag,
        "events": events,
        "estimated": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": [],
    }


def run(cfg) -> dict:
    v = validate_config(cfg)
    failed: list[str] = []
    violations: list[str] = []
    for job in v["jobs"]:
        if job["nodes"] > v["nodes"] or job["gpus_per_node"] > v["gpus_per_node"]:
            failed.append(f"job_exceeds_cluster:{job['job_id']}")
        if job["nodes"] > 1 and not job["requires_gang"]:
            violations.append(f"non_gang_multinode_job:{job['job_id']}")
    return _simulate(v, failed, violations)
