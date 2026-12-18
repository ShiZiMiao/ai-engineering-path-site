"""T1 模型 artifact：训练、保存、加载与指纹。

模型版本 = 文件 + 元数据 + 特征顺序 + 训练数据指纹。`freeze` 记录
artifact 的 sha256；`test` 只加载冻结 artifact，不在 test 上重训。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from baseline import PriceBaseline, fit_price_baseline
from features import T1_FEATURES, FeatureStats, build_matrix, fit_stats
from models import make_price_models, predict_price
from p1config import MODEL_VERSION, SEED, model_artifact_paths


class ArtifactMismatch(ValueError):
    """artifact 与当前代码/环境不匹配时抛出。"""


@dataclass(frozen=True)
class PriceBundle:
    model: object
    stats: FeatureStats
    baseline: PriceBaseline
    meta: dict[str, object]


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def data_fingerprint(frame: pd.DataFrame) -> str:
    """对原始表做确定性 CSV 指纹；同一 pandas 版本下可复现。"""
    payload = frame.to_csv(index=False).encode("utf-8")
    return sha256_bytes(payload)


def train_price_bundle(
    train: pd.DataFrame,
    data_sha256: str,
    seed: int = SEED,
) -> PriceBundle:
    """只用 train 的已成交行训练 T1 HistGBM；基线也只用 train 拟合。"""
    sold = train[pd.to_numeric(train["sold_price"], errors="coerce").notna()].reset_index(drop=True)
    if sold.empty:
        raise ValueError("train 中没有已成交样本")
    stats = fit_stats(sold, "t1")
    x_train = build_matrix(sold, "t1", stats).to_numpy(dtype=float)
    y_train = pd.to_numeric(sold["sold_price"], errors="coerce").to_numpy(dtype=float)
    model = make_price_models()["hist"]
    model.fit(x_train, y_train)
    baseline = fit_price_baseline(train)
    meta: dict[str, object] = {
        "model_version": MODEL_VERSION,
        "model_family": "HistGradientBoostingRegressor",
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "feature_names": list(T1_FEATURES),
        "seed": seed,
        "n_train": int(len(sold)),
        "train_price_max": float(np.max(y_train)),
        "data_sha256": data_sha256,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return PriceBundle(model=model, stats=stats, baseline=baseline, meta=meta)


def save_bundle(bundle: PriceBundle, artifact_dir: Path) -> tuple[Path, Path]:
    model_path, meta_path = model_artifact_paths(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": bundle.model, "stats": bundle.stats, "baseline": bundle.baseline},
        model_path,
    )
    meta_path.write_text(
        json.dumps(bundle.meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return model_path, meta_path


def load_bundle(artifact_dir: Path, strict: bool = True) -> PriceBundle:
    model_path, meta_path = model_artifact_paths(artifact_dir)
    if not model_path.exists() or not meta_path.exists():
        raise ArtifactMismatch(
            f"缺少模型 artifact：{model_path} / {meta_path}；先运行 python main.py train"
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("model_version") != MODEL_VERSION:
        raise ArtifactMismatch(f"模型版本不一致：{meta.get('model_version')} != {MODEL_VERSION}")
    if list(meta.get("feature_names", [])) != list(T1_FEATURES):
        raise ArtifactMismatch("特征顺序与 T1_FEATURES 不一致；重新 train 后再 predict")
    if strict:
        if meta.get("sklearn_version") != sklearn.__version__:
            raise ArtifactMismatch(
                "scikit-learn 版本不一致："
                f"{meta.get('sklearn_version')} != {sklearn.__version__}；"
                "换回匹配环境或重新 train"
            )
        if meta.get("numpy_version") != np.__version__:
            raise ArtifactMismatch(
                "numpy 版本不一致："
                f"{meta.get('numpy_version')} != {np.__version__}；"
                "换回匹配环境或重新 train"
            )
    payload = joblib.load(model_path)
    return PriceBundle(
        model=payload["model"],
        stats=payload["stats"],
        baseline=payload["baseline"],
        meta=meta,
    )


def artifact_sha256(artifact_dir: Path) -> str:
    model_path, _meta_path = model_artifact_paths(artifact_dir)
    if not model_path.exists():
        raise ArtifactMismatch(f"缺少模型 artifact：{model_path}")
    return sha256_file(model_path)


def model_latency(
    bundle: PriceBundle,
    frame: pd.DataFrame,
    n: int = 200,
) -> dict[str, float | int]:
    """单条、CPU、特征已就绪的 P95 延迟；只用于报告，不用于选型。"""
    import time

    sample = frame.head(n)
    x = build_matrix(sample, "t1", bundle.stats).to_numpy(dtype=float)
    for row in x[:10]:
        predict_price(bundle.model, row.reshape(1, -1))
    timings: list[float] = []
    for row in x:
        start = time.perf_counter()
        predict_price(bundle.model, row.reshape(1, -1))
        timings.append((time.perf_counter() - start) * 1_000.0)
    return {
        "n": len(timings),
        "p50_ms": float(np.percentile(timings, 50)),
        "p95_ms": float(np.percentile(timings, 95)),
    }
