"""第 36 章 P1 交付常量：版本、验收线、路径与冻结口径。

这些值是教学口径，不是平台规则；冻结前的值来自第 34/35 章，
冻结后写进 `freeze.json`，`test` 只读冻结结果。
"""

from __future__ import annotations

from pathlib import Path

SEED = 2035
MODEL_VERSION = "t1-hist-v1"
RULE_VERSION = "t2-rule-v1"

T1_TARGET_MAE = 22.0
T1_MIN_MAE = 23.326
T1_RELATIVE_TARGET = 0.90
T2_CAPACITY = 0.05
T2_TARGET_RECALL = 0.358
T1_FALLBACK_MULTIPLIER = 3.0
LATENCY_LIMIT_MS = 200.0

ARTIFACT_DIR = Path("artifacts")
REPORT_DIR = Path("reports")
RUNS_PATH = Path("runs.jsonl")
FREEZE_PATH = Path("freeze.json")
CHARTER_PATH = Path("P1_CHARTER.md")
REPORT_PATH = Path("REPORT.md")
REPORT_NOTES_PATH = Path("REPORT_NOTES.md")
REPRO_PATH = Path("REPRODUCIBILITY.md")
MANIFEST_PATH = Path("manifest.json")
EXPLAIN_PATH = Path("EXPLAIN.md")
TEST_RUNS_PATH = Path("TEST_RUNS.md")


def model_artifact_paths(artifact_dir: Path = ARTIFACT_DIR) -> tuple[Path, Path]:
    """返回 (模型文件, 元数据文件)。"""
    return (
        artifact_dir / f"{MODEL_VERSION.replace('-', '_')}.joblib",
        artifact_dir / f"{MODEL_VERSION.replace('-', '_')}.meta.json",
    )
