"""冻结：在 test 之前把验收线、模型 artifact、阈值与 test split 固定下来。

`freeze.json` 是 test 的入场券；charter 或 artifact 变了，`test` 必须拒绝。
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from artifacts import PriceBundle, artifact_sha256, sha256_file
from baseline import score_risk
from p1config import (
    FREEZE_PATH,
    MODEL_VERSION,
    T1_FALLBACK_MULTIPLIER,
    T1_MIN_MAE,
    T1_TARGET_MAE,
    T2_CAPACITY,
    T2_TARGET_RECALL,
)
from predict import threshold_from_capacity


class FreezeError(RuntimeError):
    """冻结缺失、过期或不一致时抛出。"""


FREEZE_START = "<!-- freeze:start -->"
FREEZE_END = "<!-- freeze:end -->"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def split_fingerprint(test: pd.DataFrame) -> str:
    """test 的 id + 上架日指纹；不读标签。"""
    columns = ["listing_id", "listed_at"]
    payload = test.loc[:, columns].to_csv(index=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def read_charter_values(charter_path: Path) -> dict[str, object]:
    if not charter_path.exists():
        raise FreezeError(f"缺少章程：{charter_path}")
    text = charter_path.read_text(encoding="utf-8")
    if FREEZE_START not in text or FREEZE_END not in text:
        raise FreezeError(f"{charter_path} 缺少 freeze 标记块")
    block = text.split(FREEZE_START, 1)[1].split(FREEZE_END, 1)[0].strip()
    block = re.sub(r"^```(?:json)?\s*", "", block)
    block = re.sub(r"\s*```$", "", block)
    try:
        values = json.loads(block)
    except json.JSONDecodeError as exc:
        raise FreezeError(f"freeze 块不是合法 JSON：{exc}") from exc
    if not isinstance(values, dict):
        raise FreezeError("freeze 块必须是 JSON 对象")
    for key in ("t1_target_mae", "t1_min_mae", "t2_decision", "t2_capacity"):
        if key not in values:
            raise FreezeError(f"freeze 块缺少字段：{key}")
    if float(values["t1_min_mae"]) < float(values["t1_target_mae"]):
        raise FreezeError("t1_min_mae 不能小于 t1_target_mae（最小可接受线应比目标线宽松）")
    return values


def git_commit() -> str:
    """L2 需要；L1 没有 Git 时返回 not-a-git-repo。"""
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "not-a-git-repo"
    return f"{sha}-dirty" if dirty else sha


def build_freeze(
    charter_path: Path,
    artifact_dir: Path,
    val: pd.DataFrame,
    test: pd.DataFrame,
    bundle: PriceBundle,
    output_path: Path = FREEZE_PATH,
) -> dict[str, object]:
    values = read_charter_values(charter_path)
    val_scores = score_risk(val, bundle.baseline)
    threshold = threshold_from_capacity(val_scores, float(values["t2_capacity"]))
    payload: dict[str, object] = {
        "schema_version": 1,
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": git_commit(),
        "charter_sha256": sha256_file(charter_path),
        "artifact_sha256": artifact_sha256(artifact_dir),
        "model_version": MODEL_VERSION,
        "test_split_sha256": split_fingerprint(test),
        "n_test": int(len(test)),
        "t1_target_mae": float(values["t1_target_mae"]),
        "t1_min_mae": float(values["t1_min_mae"]),
        "t1_fallback_multiplier": T1_FALLBACK_MULTIPLIER,
        "t1_default_target_mae": T1_TARGET_MAE,
        "t1_default_min_mae": T1_MIN_MAE,
        "t2_decision": str(values["t2_decision"]),
        "t2_capacity": float(values["t2_capacity"]),
        "t2_threshold": threshold,
        "t2_target_recall": T2_TARGET_RECALL,
        "t2_default_capacity": T2_CAPACITY,
    }
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return payload


def load_freeze(path: Path = FREEZE_PATH) -> dict[str, object]:
    if not path.exists():
        raise FreezeError(f"缺少 {path}；先运行 python main.py freeze")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise FreezeError("freeze schema_version 不是 1")
    return payload


def assert_freeze_matches(
    freeze: dict[str, object],
    charter_path: Path,
    artifact_dir: Path,
    test: pd.DataFrame,
    val: pd.DataFrame | None = None,
    bundle: PriceBundle | None = None,
) -> None:
    if freeze.get("charter_sha256") != sha256_file(charter_path):
        raise FreezeError("章程在冻结后发生变化；重新 freeze，或恢复原章程")
    if freeze.get("artifact_sha256") != artifact_sha256(artifact_dir):
        raise FreezeError("模型 artifact 在冻结后发生变化；重新 train + freeze")
    if freeze.get("test_split_sha256") != split_fingerprint(test):
        raise FreezeError("test split 在冻结后发生变化；检查切分/数据")
    if freeze.get("model_version") != MODEL_VERSION:
        raise FreezeError("冻结的模型版本与当前代码不一致")

    values = read_charter_values(charter_path)
    for key in ("t1_target_mae", "t1_min_mae"):
        if float(freeze.get(key, -1.0)) != float(values[key]):
            raise FreezeError(f"{key} 在 freeze.json 与章程之间不一致；重新 freeze")
    if freeze.get("t2_decision") != values["t2_decision"]:
        raise FreezeError("t2_decision 在 freeze.json 与章程之间不一致；重新 freeze")
    if float(freeze.get("t2_capacity", -1.0)) != float(values["t2_capacity"]):
        raise FreezeError("t2_capacity 在 freeze.json 与章程之间不一致；重新 freeze")
    if float(freeze.get("t1_fallback_multiplier", -1.0)) != T1_FALLBACK_MULTIPLIER:
        raise FreezeError("t1_fallback_multiplier 在冻结后发生变化；重新 freeze")
    if val is not None and bundle is not None:
        observed = val_threshold(
            bundle,
            val,
            float(freeze["t2_capacity"]),
        )
        if abs(float(freeze.get("t2_threshold", -1.0)) - observed) > 1e-9:
            raise FreezeError("t2_threshold 与当前 val 容量算出的阈值不一致；重新 freeze")


def val_threshold(bundle: PriceBundle, val: pd.DataFrame, capacity: float) -> float:
    return threshold_from_capacity(np.asarray(score_risk(val, bundle.baseline)), capacity)
