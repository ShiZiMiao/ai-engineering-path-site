"""复现清单：把代码、数据、配置、模型、命令、结果写成 manifest + 人读文档。

复现不是“同一个 seed”一句话；`manifest.json` 记录可核对的指纹与版本，
`REPRODUCIBILITY.md` 记录怎么重跑、哪些不能复现。
"""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from artifacts import PriceBundle, artifact_sha256, data_fingerprint
from freeze import split_fingerprint
from p1config import (
    MANIFEST_PATH,
    MODEL_VERSION,
    REPRO_PATH,
    SEED,
)
from split import Splits


class ManifestError(RuntimeError):
    """manifest 与当前数据/模型不一致时抛出。"""


def _versions() -> dict[str, str]:
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__,
        "joblib": joblib.__version__,
    }


def collect_manifest(
    raw: pd.DataFrame,
    splits: Splits,
    bundle: PriceBundle,
    freeze: dict[str, object],
    artifact_dir: Path,
) -> dict[str, object]:
    current_sha = data_fingerprint(raw)
    if bundle.meta.get("data_sha256") != current_sha:
        raise ManifestError(
            "当前原始表指纹与 artifact 元数据不一致；数据/生成器变了，"
            "先重新 train（再 freeze/test），不要复用旧 manifest"
        )
    return {
        "schema_version": 1,
        "project": "P1 定价与风险",
        "model_version": MODEL_VERSION,
        "runtime": _versions(),
        "seed": SEED,
        "git_commit": freeze.get("git_commit", "not-a-git-repo"),
        "data": {
            "source": "data.py",
            "rows": int(len(raw)),
            "columns": int(raw.shape[1]),
            "sha256": bundle.meta.get("data_sha256", ""),
            "split": {
                "train": int(len(splits.train)),
                "val": int(len(splits.val)),
                "test": int(len(splits.test)),
            },
            "test_split_sha256": freeze.get("test_split_sha256", ""),
        },
        "features": {
            "t1_count": int(len(bundle.meta.get("feature_names", []))),
            "fit_on": "train",
            "feature_names": bundle.meta.get("feature_names", []),
        },
        "model": {
            "version": MODEL_VERSION,
            "artifact_sha256": artifact_sha256(artifact_dir),
            "meta": bundle.meta,
        },
        "freeze": {
            "frozen_at": freeze.get("frozen_at"),
            "charter_sha256": freeze.get("charter_sha256"),
            "t1_target_mae": freeze.get("t1_target_mae"),
            "t1_min_mae": freeze.get("t1_min_mae"),
            "t1_fallback_multiplier": freeze.get("t1_fallback_multiplier"),
            "t2_decision": freeze.get("t2_decision"),
            "t2_threshold": freeze.get("t2_threshold"),
        },
        "commands": [
            "python main.py train",
            "python main.py freeze",
            "python main.py test",
            "python main.py report",
            "python main.py repro",
        ],
        "results": {
            "report": "REPORT.md",
            "test_run": "reports/test_run.json",
            "runs": "runs.jsonl",
            "explain": "EXPLAIN.md",
        },
        "limitations": [
            "合成教学挂牌表，不是平台真实挂牌/成交/规模",
            "T1 只用已成交行；T2 的 risk_label 是代理标签，不是欺诈真值",
            "卖家历史是独立教学快照，不是 as-of 特征",
            "test 只评 T1 一次；T2 未开箱",
        ],
    }


def write_manifest(manifest: dict[str, object], path: Path = MANIFEST_PATH) -> Path:
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _short(value: object, n: int = 12) -> str:
    text = str(value) if value is not None else ""
    return f"{text[:n]}…" if len(text) > n else text


def render_repro(manifest: dict[str, object]) -> str:
    runtime = manifest["runtime"]
    data = manifest["data"]
    model = manifest["model"]
    freeze = manifest["freeze"]
    lines = [
        "# P1 复现清单",
        "",
        "> 代码、数据、配置、模型、命令、结果六项可追溯；换一台机器按本页重跑。",
        "> 数据是合成教学挂牌表，不是平台真实挂牌/成交；`risk_label` 是代理标签。",
        "",
        "## 1. 六项清单",
        "",
        "| 项 | 本次值 | 在哪核对 |",
        "|---|---|---|",
        f"| 代码 commit | `{manifest['git_commit']}` | `git rev-parse HEAD`；脏工作区带 `-dirty` |",
        f"| 数据指纹 | `{_short(data['sha256'], 20)}` | `data.py`、`seed={manifest['seed']}` |",
        f"| 模型版本 | `{model['version']}`（artifact `{_short(model['artifact_sha256'], 20)}`） | "
        f"`{model['meta'].get('model_family')}`，特征顺序见 meta |",
        f"| seed/config | `seed={manifest['seed']}`；固定超参见 `models.py` | 第 35 章表 35.3 |",
        "| 复跑命令 | `train` → `freeze` → `test` → `report` → `repro` | `README.md` |",
        "| 结果位置 | `REPORT.md`、`reports/test_run.json`、`runs.jsonl`、`EXPLAIN.md` | 本目录 |",
        "",
        "## 2. 运行环境",
        "",
        f"- Python {runtime['python']}；{runtime['platform']}",
        f"- numpy {runtime['numpy']}；pandas {runtime['pandas']}；"
        f"scikit-learn {runtime['scikit-learn']}；joblib {runtime['joblib']}",
        "- 无 GPU、无 API key；安装依赖联网一次，运行不联网。",
        "",
        "## 3. 数据与切分",
        "",
        f"- 原始表：{data['rows']} 行 × {data['columns']} 列；`seed={manifest['seed']}`。",
        f"- 切分：train/val/test = {data['split']['train']}/{data['split']['val']}/"
        f"{data['split']['test']}（按 `listed_at` 日期边界）。",
        f"- test split 指纹：`{_short(data['test_split_sha256'], 20)}`。",
        f"- 特征：T1 {manifest['features']['t1_count']} 列；编码/插补只在 "
        f"{manifest['features']['fit_on']} 上 fit。",
        "",
        "## 4. 冻结与 test",
        "",
        f"- 冻结时间：{freeze['frozen_at']}；模型：`{model['version']}`。",
        f"- T1 验收线：目标 MAE ≤ {freeze['t1_target_mae']}，最小可接受 ≤ {freeze['t1_min_mae']}。",
        f"- T2：{freeze['t2_decision']}；阈值 {freeze['t2_threshold']}（val 定，test 不重算）。",
        '- test 只评 T1 一次；重跑需 `--rerun "reason"`，追加到 `TEST_RUNS.md`。',
        "",
        "## 5. 已知限制",
        "",
    ]
    for item in manifest["limitations"]:
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## 6. 不能复现的部分",
            "",
            "- 不同 scikit-learn/numpy 版本下，模型文件可能无法加载；先对齐版本，"
            "或按 `train` 重训。",
            "- 浮点指标可能在小数末位不同；报告保留三位小数，差异不改变判定。",
            "- 没有 Git 时 manifest 写 `not-a-git-repo`；L2 需要补 commit。",
            "",
        ]
    )
    return "\n".join(lines)


def write_repro(
    manifest: dict[str, object],
    manifest_path: Path = MANIFEST_PATH,
    repro_path: Path = REPRO_PATH,
) -> tuple[Path, Path]:
    write_manifest(manifest, manifest_path)
    repro_path.write_text(render_repro(manifest), encoding="utf-8")
    return manifest_path, repro_path


def check_manifest(
    path: Path = MANIFEST_PATH,
    raw: pd.DataFrame | None = None,
    splits: Splits | None = None,
    artifact_dir: Path | None = None,
) -> list[str]:
    problems: list[str] = []
    if not path.exists():
        return [f"缺少 {path}"]
    payload = json.loads(path.read_text(encoding="utf-8"))
    for key in ("schema_version", "model_version", "runtime", "data", "model", "freeze"):
        if key not in payload:
            problems.append(f"manifest 缺字段：{key}")
    if payload.get("schema_version") != 1:
        problems.append("manifest schema_version 不是 1")
    for key in ("commands", "results", "limitations"):
        if not payload.get(key):
            problems.append(f"manifest 缺内容：{key}")
    if raw is not None:
        if payload.get("data", {}).get("sha256") != data_fingerprint(raw):
            problems.append("manifest 数据指纹与当前原始表不一致")
    if splits is not None:
        if payload.get("data", {}).get("test_split_sha256") != split_fingerprint(splits.test):
            problems.append("manifest test split 指纹与当前切分不一致")
    if artifact_dir is not None:
        try:
            current = artifact_sha256(artifact_dir)
        except Exception as exc:  # artifact 缺失/版本不一致都算 manifest 过期
            problems.append(f"无法核对 artifact：{exc}")
        else:
            if payload.get("model", {}).get("artifact_sha256") != current:
                problems.append("manifest artifact 指纹与当前模型不一致")
    return problems
