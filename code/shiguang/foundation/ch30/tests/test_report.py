from __future__ import annotations

from report import build_report


def test_build_report_accepts_threshold_metrics_with_auc() -> None:
    text = build_report(
        n_rows=360,
        positive_rate=100 / 360,
        split_sizes={"train": 216, "val": 72, "test": 72},
        feature_names=["listed_price"],
        baseline_metrics={"mae": 15.526, "rmse": 19.930, "r2": 0.933},
        baseline_cls={
            "accuracy": 0.7,
            "precision": 0.5,
            "recall": 0.4,
            "f1": 0.44,
            "roc_auc": 0.7,
        },
        baseline_threshold=0.1,
        linear_metrics={"mae": 10.323, "rmse": 12.449, "r2": 0.974},
        logistic_ours={
            "accuracy": 0.750,
            "precision": 0.545,
            "recall": 0.600,
            "f1": 0.571,
            "roc_auc": 0.838,
        },
        logistic_metrics={
            "accuracy": 0.736,
            "precision": 0.583,
            "recall": 0.700,
            "f1": 0.636,
            "roc_auc": 0.812,
        },
        logistic_threshold=0.288,
        tuning={
            "best_params": {"model__C": 0.001},
            "cv_mean": 0.889,
            "cv_std": 0.035,
        },
    )
    assert "0.288" in text
    assert "0.636" in text
    assert "0.812" in text
