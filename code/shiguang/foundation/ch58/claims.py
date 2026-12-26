"""结论强度：按证据给 claim 分级，并给出改写提示。

四级：实测 / 受控对比 / 估算 / 推测。级别标结论，不标读数；
每条 claim 只标一级，并保留证据位置、限定与“不能说什么”。
"""

from __future__ import annotations

from pathlib import Path

from common import ARCHIVE_DIR, LEVELS, PROJECTS, RESULTS_DIR, read_csv, read_json, write_json

OVERREACH_TERMS = (
    "普遍",
    "所有",
    "全面",
    "一定",
    "证明",
    "完全",
    "稳定",
    "显著",
    "可直接上线",
    "达到可用",
    "学到了",
)


def _has_test(project_dir: Path) -> bool:
    csv_path = project_dir / "metrics.csv"
    if csv_path.exists():
        return any(row.get("split") == "test" for row in read_csv(csv_path))
    json_path = project_dir / "metrics.json"
    if json_path.exists():
        payload = read_json(json_path)
        if payload.get("split") == "test":
            return True
        return any(route.get("split") == "test" for route in payload.get("routes", []))
    return False


def _resolve(payload: object, key: str) -> object:
    current = payload
    for part in key.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list):
            found = None
            for item in current:
                if isinstance(item, dict) and item.get("name") == part:
                    found = item
                    break
            current = found
        else:
            return None
        if current is None:
            return None
    return current


def _metric_evidence(
    project_dir: Path, claim: dict
) -> tuple[bool, str, object | None, int | None, str | None, list]:
    name = claim.get("metric_file")
    key = claim.get("metric_key")
    if not name or not key:
        return False, "metric_file/metric_key 缺失", None, None, None, []
    path = project_dir / name
    if not path.exists():
        return False, f"缺 {name}", None, None, None, []
    if path.suffix == ".csv":
        rows = read_csv(path)
        if not rows or key not in rows[0]:
            return False, f"CSV 缺列 {key}", None, None, None, []
        raw = rows[-1].get(key, "")
        try:
            value = float(raw)
        except ValueError:
            return False, f"CSV 列 {key} 不是数值", None, None, None, []
        return True, "csv", value, None, None, []
    payload = read_json(path)
    value = _resolve(payload, key)
    if value is None:
        return False, f"JSON 缺键 {key}", None, None, None, []
    n = payload.get("n")
    split = payload.get("split")
    seeds = payload.get("seeds", [])
    if key.startswith("routes."):
        route_name = key.split(".")[1]
        for route in payload.get("routes", []):
            if route.get("name") == route_name:
                n = route.get("n", n)
                split = route.get("split", split)
                seeds = route.get("seeds", seeds)
    return True, "json", value, n, split, seeds


def _baseline_exists(project_dir: Path, claim: dict) -> bool:
    baseline = claim.get("baseline")
    metric_file = claim.get("metric_file")
    if not baseline or not metric_file:
        return True
    path = project_dir / metric_file
    if not path.exists() or path.suffix != ".json":
        return True
    payload = read_json(path)
    if "routes" in payload:
        return any(route.get("name") == baseline for route in payload["routes"])
    if "cfg_sweep" in payload:
        return baseline in payload["cfg_sweep"]
    return True


def _overreach(text: str) -> list[str]:
    return [term for term in OVERREACH_TERMS if term in text]


def _cap(level: str, ceiling: str) -> str:
    return level if LEVELS[level] <= LEVELS[ceiling] else ceiling


def _supported_level(claim: dict, metric_ok: bool, has_test: bool) -> str:
    claim_type = claim.get("claim_type", "reading")
    if claim_type == "reading":
        return "实测" if metric_ok else "推测"
    if claim_type == "comparison":
        if not claim.get("baseline") or not metric_ok:
            return "推测"
        if not claim.get("same_protocol"):
            return "估算"
        if len(claim.get("seeds", [])) < 2:
            return "估算"
        return "受控对比"
    if claim_type == "generalization":
        return "估算" if has_test else "推测"
    if claim_type == "quality":
        return "实测" if claim.get("human_eval") else "推测"
    if claim_type == "cost":
        return "实测" if claim.get("basis") == "measured" else "估算"
    return "推测"


def evaluate_claim(project_dir: Path, claim: dict) -> dict:
    """给一条 claim 计算 supported_level、缺口与改写提示。"""
    missing: list[str] = []
    warnings: list[str] = []

    for source in claim.get("source_files", []):
        if not (project_dir / source).exists():
            missing.append(f"缺证据文件 {source}")

    metric_ok, metric_note, metric_value, metric_n, metric_split, metric_seeds = _metric_evidence(
        project_dir, claim
    )
    if not metric_ok:
        missing.append(metric_note)
    else:
        expected = claim.get("expected_value")
        if expected is not None and metric_value is not None:
            if abs(float(expected) - float(metric_value)) > 1e-4:
                missing.append(f"claim 数值 {expected} 与指标文件 {metric_value} 不一致")
                metric_ok = False
        claim_n = claim.get("n")
        if isinstance(claim_n, int) and isinstance(metric_n, int) and claim_n != metric_n:
            missing.append(f"claim n={claim_n} 与指标 n={metric_n} 不一致")
            metric_ok = False
        claim_split = claim.get("split")
        if claim_split and metric_split and claim_split != metric_split:
            missing.append(f"claim split={claim_split} 与指标 split={metric_split} 不一致")
            metric_ok = False
        claim_seeds = claim.get("seeds", [])
        if claim_seeds and metric_seeds and not set(claim_seeds).issubset(set(metric_seeds)):
            missing.append("claim seed 不在指标文件的 seed 列表里")
            metric_ok = False

    claim_type = claim.get("claim_type", "reading")
    if claim_type == "comparison" and not _baseline_exists(project_dir, claim):
        missing.append("baseline 不在指标文件里")
        metric_ok = False

    has_test = _has_test(project_dir)
    if claim.get("split") == "test" and not has_test:
        missing.append("claim 指向 test，但档案没有 test 读数")
    if claim.get("split") == "val":
        warnings.append("val 是选择集；不能当 test 用")

    if claim_type in {"reading", "comparison", "generalization"} and not claim.get("slices"):
        warnings.append("未报切片；总指标可能掩盖切片差异")
    n = claim.get("n")
    if isinstance(n, int) and n < 100:
        warnings.append(f"n={n}；区间可能很宽")
    if claim_type == "comparison" and len(claim.get("seeds", [])) < 2:
        warnings.append("单 seed；受控对比需要 ≥2 seed（或 seed 范围）")
    if claim_type == "reading" and len(claim.get("seeds", [])) < 2:
        if claim.get("seeds"):
            warnings.append("单 seed；只能说明这一次")
        else:
            warnings.append("seed 未记录；复跑未验证")

    overreach = _overreach(claim.get("text", ""))
    if overreach:
        warnings.append(f"过度词：{'、'.join(overreach)}")

    supported = _supported_level(claim, metric_ok, has_test)
    if overreach:
        ceiling = "推测" if claim_type in {"generalization", "quality"} else "估算"
        supported = _cap(supported, ceiling)

    claimed = claim.get("claimed_level", "推测")
    if claimed not in LEVELS:
        claimed = "推测"
    if missing:
        status = "未验证"
    elif LEVELS[supported] < LEVELS[claimed]:
        status = "降级"
    else:
        status = "成立"

    hints: list[str] = []
    if overreach:
        hints.append("删掉“普遍/全面/学到/可用”等词，改成限定范围")
    if missing:
        hints.append("补证据文件，或把结论标为“未验证”")
    if claim_type == "comparison" and len(claim.get("seeds", [])) < 2:
        hints.append("补第二个 seed，或写明“单 seed，不能说明稳定性”")
    if claim.get("split") == "val" and not has_test:
        hints.append("补 test，或写明“只到 val，不外推”")
    if not claim.get("slices"):
        hints.append("补切片/失败类型，别只报总指标")

    return {
        **claim,
        "supported_level": supported,
        "status": status,
        "missing": missing,
        "warnings": warnings,
        "overreach": bool(overreach),
        "rewrite_hint": "；".join(hints) if hints else "无",
    }


def run_claims(archive_dir: Path = ARCHIVE_DIR, results_dir: Path = RESULTS_DIR) -> dict:
    """审计三份档案的 8 条 claim，写 ``results/claims.json``。"""
    payload = {"levels": list(LEVELS), "projects": []}
    for project in PROJECTS:
        project_dir = archive_dir / project
        path = project_dir / "claims.json"
        if not path.exists():
            payload["projects"].append({"project": project, "error": "claims.json missing"})
            continue
        claims = [evaluate_claim(project_dir, claim) for claim in read_json(path).get("claims", [])]
        payload["projects"].append({"project": project, "claims": claims})
    write_json(results_dir / "claims.json", payload)
    return payload
