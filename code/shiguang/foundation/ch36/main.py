"""第 36 章命令行入口：训练、预测、冻结、一次性 test、报告、复现与解释。

所有命令都在 `code/shiguang/foundation/ch36/` 下运行；test 只在 freeze 之后执行一次，
默认拒绝重跑，重跑必须给出理由并追加到 `TEST_RUNS.md`。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from artifacts import (
    ArtifactMismatch,
    artifact_sha256,
    data_fingerprint,
    load_bundle,
    save_bundle,
    train_price_bundle,
)
from baseline import evaluate_risk, score_risk
from checks import check_data
from data import load_data
from explain import compute_importance, local_compare, make_figure, write_explain
from features import T1_FEATURES
from final_eval import evaluate_t1_test, write_test_run
from freeze import (
    FreezeError,
    assert_freeze_matches,
    build_freeze,
    git_commit,
    load_freeze,
)
from p1config import (
    ARTIFACT_DIR,
    CHARTER_PATH,
    EXPLAIN_PATH,
    FREEZE_PATH,
    MANIFEST_PATH,
    MODEL_VERSION,
    REPORT_DIR,
    REPORT_PATH,
    REPRO_PATH,
    RUNS_PATH,
    SEED,
    T1_FALLBACK_MULTIPLIER,
    T2_CAPACITY,
    TEST_RUNS_PATH,
)
from predict import load_listing, predict_t1, predict_t2, threshold_from_capacity
from report import check_report, load_test_run, write_report, write_template
from repro import ManifestError, check_manifest, collect_manifest, write_repro
from runs import append_run, print_runs


def _die(message: str, code: int = 2) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def _print_missing(raw: pd.DataFrame) -> None:
    columns = ("category", "model", "condition", "usage_months", "has_box", "title")
    parts = [f"{name} {int(raw[name].isna().sum())}" for name in columns]
    print("missing: " + ", ".join(parts))


def cmd_data(args: argparse.Namespace) -> None:
    raw, splits = load_data(SEED)
    sold = raw["sold_price"].notna()
    risk = raw["risk_label"].astype(int)
    print(f"raw: {len(raw)} rows x {raw.shape[1]} cols")
    print(f"unique listing_id: {raw['listing_id'].nunique()}")
    print(f"duplicate rows: {len(raw) - raw['listing_id'].nunique()}")
    print(f"sold: {int(sold.sum())}/{len(raw)} = {sold.mean():.3f}")
    print(f"risk: {int(risk.sum())}/{len(raw)} = {risk.mean():.3f}")
    print(
        f"split: train={len(splits.train)} val={len(splits.val)} "
        f"test={len(splits.test)}（test 封存）"
    )
    _print_missing(raw)


def cmd_train(args: argparse.Namespace) -> None:
    raw, splits = load_data(SEED)
    fingerprint = data_fingerprint(raw)
    bundle = train_price_bundle(splits.train, fingerprint, SEED)
    model_path, meta_path = save_bundle(bundle, ARTIFACT_DIR)
    digest = artifact_sha256(ARTIFACT_DIR)
    append_run(
        {
            "run_id": MODEL_VERSION,
            "task": "T1",
            "model": "HistGBM",
            "features": "27",
            "seed": SEED,
            "primary": "val MAE（第 35 章 20.118）",
            "guardrails": "RMSE/P95/延迟见 compare",
            "p95_ms": "",
            "command": "python main.py train",
            "conclusion": "artifact 已生成，待 freeze",
            "git_commit": git_commit(),
        },
        RUNS_PATH,
    )
    print(f"raw: {len(raw)} rows x {raw.shape[1]} cols")
    print(
        f"split: train={len(splits.train)} val={len(splits.val)} "
        f"test={len(splits.test)}（test 封存）"
    )
    print(f"T1 train sold: {bundle.meta['n_train']}")
    print(f"model: {MODEL_VERSION}")
    print(f"artifact: {model_path.as_posix()}")
    print(f"meta: {meta_path.as_posix()}")
    print(f"artifact sha256: {digest}")
    print(f"data sha256: {fingerprint}")


def cmd_predict(args: argparse.Namespace) -> None:
    _raw, splits = load_data(SEED)
    try:
        bundle = load_bundle(ARTIFACT_DIR)
    except ArtifactMismatch as exc:
        _die(str(exc))
    listing = load_listing(args.input)
    freeze: dict[str, object] | None = None
    if FREEZE_PATH.exists():
        try:
            freeze = load_freeze(FREEZE_PATH)
            assert_freeze_matches(
                freeze,
                CHARTER_PATH,
                ARTIFACT_DIR,
                splits.test,
                splits.val,
                bundle,
            )
        except (FreezeError, ArtifactMismatch) as exc:
            _die(f"冻结校验失败，拒绝预测：{exc}")
    if args.task == "t1":
        multiplier = (
            float(freeze["t1_fallback_multiplier"])
            if freeze is not None
            else T1_FALLBACK_MULTIPLIER
        )
        payload = predict_t1(bundle, listing, multiplier)
    else:
        if freeze is not None:
            threshold = float(freeze["t2_threshold"])
        else:
            scores = score_risk(splits.val, bundle.baseline)
            threshold = threshold_from_capacity(scores, T2_CAPACITY)
        payload = predict_t2(bundle, listing, threshold)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_threshold(args: argparse.Namespace) -> None:
    _raw, splits = load_data(SEED)
    try:
        bundle = load_bundle(ARTIFACT_DIR)
    except ArtifactMismatch as exc:
        _die(str(exc))
    scores = score_risk(splits.val, bundle.baseline)
    threshold = threshold_from_capacity(scores, T2_CAPACITY)
    metrics = evaluate_risk(splits.val, scores, T2_CAPACITY)
    print(
        f"T2 val n: {metrics['n']} positives: {metrics['positives']} "
        f"capacity: {metrics['capacity']}"
    )
    print(f"threshold: {threshold:.6f}")
    print(f"baseline recall: {metrics['recall_at_capacity']:.3f}")
    print("note: 阈值只从 val 定；test 不重算，也不在 test 上调容量。")


def cmd_freeze(args: argparse.Namespace) -> None:
    _raw, splits = load_data(SEED)
    if (REPORT_DIR / "test_run.json").exists():
        _die("test 已运行；要重新 freeze 需要新版本/新 test，不能覆盖已交付报告")
    try:
        bundle = load_bundle(ARTIFACT_DIR)
        payload = build_freeze(
            CHARTER_PATH,
            ARTIFACT_DIR,
            splits.val,
            splits.test,
            bundle,
            FREEZE_PATH,
        )
    except (FreezeError, ArtifactMismatch) as exc:
        _die(str(exc))
    print(f"charter: {CHARTER_PATH.as_posix()} sha256={payload['charter_sha256'][:16]}…")
    print(f"model: {payload['model_version']} sha256={payload['artifact_sha256'][:16]}…")
    print(f"t1: target MAE <= {payload['t1_target_mae']}; min <= {payload['t1_min_mae']}")
    print(
        f"t2: {payload['t2_decision']}; capacity={payload['t2_capacity']:.2%}; "
        f"threshold={payload['t2_threshold']:.6f}"
    )
    print(f"test split: {payload['n_test']} rows sha256={payload['test_split_sha256'][:16]}…")
    print(f"git: {payload['git_commit']}")
    print(f"freeze: {FREEZE_PATH.as_posix()}")


def _append_test_run(
    payload: dict[str, object],
    reason: str,
    previous: dict[str, object] | None,
) -> None:
    exists = TEST_RUNS_PATH.exists()
    with TEST_RUNS_PATH.open("a", encoding="utf-8") as handle:
        if not exists:
            handle.write("# P1 test 运行记录\n\n")
            handle.write("> test 只服务交付决定；重跑必须写理由，不覆盖历史。\n\n")
        who = os.environ.get("USERNAME") or os.environ.get("USER") or "unknown"
        previous_text = "—"
        if previous is not None:
            previous_text = (
                f"{previous.get('decision')}；MAE {previous.get('model', {}).get('mae')}"
            )
        handle.write(
            f"- {datetime.now(timezone.utc).isoformat(timespec='seconds')} | "
            f"run_id={payload['run_id']} | who={who} | commit={payload['git_commit']} | "
            f"reason={reason or '首次运行'} | decision={payload['decision']} | "
            f"上一个结果={previous_text}\n"
        )


def rerun_allowed(test_exists: bool, reason: str | None) -> tuple[bool, str]:
    """test 重跑策略：首次允许；已有结果时必须给非空理由。"""
    if not test_exists:
        return True, ""
    if reason is None:
        return False, 'test 已经运行过；test 只报一次。用 --rerun "reason" 重跑。'
    if not reason.strip():
        return False, "--rerun 需要非空理由"
    return True, ""


def cmd_test(args: argparse.Namespace) -> None:
    _raw, splits = load_data(SEED)
    try:
        freeze = load_freeze(FREEZE_PATH)
        bundle = load_bundle(ARTIFACT_DIR)
    except (FreezeError, ArtifactMismatch) as exc:
        _die(f"{exc}；先运行 python main.py train + freeze")
    try:
        assert_freeze_matches(
            freeze,
            CHARTER_PATH,
            ARTIFACT_DIR,
            splits.test,
            splits.val,
            bundle,
        )
    except (FreezeError, ArtifactMismatch) as exc:
        _die(f"{exc}；先运行 python main.py freeze")
    test_path = REPORT_DIR / "test_run.json"
    previous = load_test_run(REPORT_DIR)
    allowed, reason = rerun_allowed(test_path.exists(), args.rerun)
    if not allowed:
        _die(reason)
    result = evaluate_t1_test(
        splits.test,
        bundle,
        float(freeze["t1_target_mae"]),
        float(freeze["t1_min_mae"]),
    )
    payload = {
        **result,
        "run_id": f"t1-test-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "frozen_at": freeze["frozen_at"],
        "git_commit": freeze["git_commit"],
        "freeze_sha256": freeze["charter_sha256"][:16],
        "t2_decision": freeze["t2_decision"],
        "t2_tested": False,
    }
    write_test_run(payload, REPORT_DIR)
    write_report(freeze, payload, REPORT_PATH)
    append_run(
        {
            "run_id": payload["run_id"],
            "task": "T1-test",
            "model": MODEL_VERSION,
            "features": "27",
            "seed": SEED,
            "primary": f"MAE {payload['model']['mae']:.3f}",
            "guardrails": (
                f"RMSE {payload['model']['rmse']:.3f} / P95 {payload['model']['p95_abs_error']:.3f}"
            ),
            "p95_ms": f"{payload['latency']['p95_ms']:.3f}",
            "command": "python main.py test",
            "conclusion": payload["decision"],
            "git_commit": payload["git_commit"],
        },
        RUNS_PATH,
    )
    _append_test_run(payload, args.rerun or "", previous)
    print("freeze: ok")
    print(f"test: T1；n={payload['n_test']} sold={payload['n_sold']}")
    print(f"baseline MAE: {payload['baseline']['mae']:.3f}")
    print(f"model MAE: {payload['model']['mae']:.3f}")
    print(
        f"diff: {payload['diff']:+.3f} ({payload['relative']:+.1%})；"
        f"95% CI [{payload['bootstrap']['low']:.3f}, {payload['bootstrap']['high']:.3f}]"
    )
    print(f"p95 latency: {payload['latency']['p95_ms']:.3f} ms")
    print(f"decision: {payload['decision']}")
    print("T2: not tested（val 未达标；保留规则兜底；test 未开箱）")
    print(f"report: {REPORT_PATH.as_posix()}")


def cmd_report(args: argparse.Namespace) -> None:
    if args.check:
        problems = check_report(REPORT_PATH)
        if problems:
            _die("\n".join(problems))
        print("report: ok（7 节 + 人工补充）")
        return
    try:
        freeze = load_freeze(FREEZE_PATH)
    except FreezeError as exc:
        _die(f"{exc}；先运行 python main.py freeze")
    test_run = load_test_run(REPORT_DIR)
    if test_run is None:
        write_template(REPORT_PATH)
        print(f"test 未运行；已写模板：{REPORT_PATH.as_posix()}（按本机复跑回填）")
        return
    write_report(freeze, test_run, REPORT_PATH)
    print(f"report: {REPORT_PATH.as_posix()}")


def cmd_repro(args: argparse.Namespace) -> None:
    if args.check:
        raw, splits = load_data(SEED)
        problems = check_manifest(MANIFEST_PATH, raw, splits, ARTIFACT_DIR)
        if problems:
            _die("\n".join(problems))
        if not REPRO_PATH.exists():
            _die(f"缺少 {REPRO_PATH}")
        print("repro: ok")
        return
    raw, splits = load_data(SEED)
    try:
        bundle = load_bundle(ARTIFACT_DIR)
        freeze = load_freeze(FREEZE_PATH)
    except (ArtifactMismatch, FreezeError) as exc:
        _die(str(exc))
    try:
        manifest = collect_manifest(raw, splits, bundle, freeze, ARTIFACT_DIR)
    except ManifestError as exc:
        _die(str(exc))
    write_repro(manifest, MANIFEST_PATH, REPRO_PATH)
    print(f"commit: {manifest['git_commit']}")
    print(f"data sha256: {manifest['data']['sha256']}")
    print(f"test split sha256: {manifest['data']['test_split_sha256']}")
    model_row = manifest["model"]
    print(f"model: {model_row['version']} sha256={model_row['artifact_sha256']}")
    print(f"manifest: {MANIFEST_PATH.as_posix()}")
    print(f"repro: {REPRO_PATH.as_posix()}")


def cmd_explain(args: argparse.Namespace) -> None:
    _raw, splits = load_data(SEED)
    try:
        bundle = load_bundle(ARTIFACT_DIR)
    except ArtifactMismatch as exc:
        _die(str(exc))
    val_sold = splits.val[
        pd.to_numeric(splits.val["sold_price"], errors="coerce").notna()
    ].reset_index(drop=True)
    importance = compute_importance(bundle, val_sold)
    listing = load_listing("examples/listing.json")
    local = local_compare(bundle, listing, val_sold)
    write_explain(importance, local, EXPLAIN_PATH)
    out = (
        Path(args.out)
        if args.out
        else (Path(__file__).resolve().parents[4] / "book/assets/images/ch36")
    )
    light = make_figure(importance["groups"], out, dark=False)
    dark = make_figure(importance["groups"], out, dark=True)
    print(f"method: {importance['method']}；val sold n={importance['n_val']}")
    for row in importance["groups"]:
        print(f"{row['group']:<6} +{float(row['importance']):.3f} MAE")
    print(
        f"local: model={local['model_price']} baseline={local['baseline_price']} "
        f"delta={local['delta']}"
    )
    print(f"explain: {EXPLAIN_PATH.as_posix()}")
    print(f"figure: {light.as_posix()} / {dark.as_posix()}")


def cmd_runs(args: argparse.Namespace) -> None:
    print_runs(RUNS_PATH)


def cmd_check(args: argparse.Namespace) -> None:
    raw, splits = load_data(SEED)
    info = check_data(raw)
    print("raw-table check（含 test 行；只做完整性断言，不建 test 特征、不评估）")
    print(f"rows: {info['rows']} unique_ids: {info['unique_ids']}")
    print(f"sold: {info['sold_rows']}/{info['rows']} = {info['sold_rate']:.3f}")
    print(f"risk: {info['risk_rows']}/{info['rows']} = {info['risk_rate']:.3f}")
    sizes = info["split_sizes"]
    print(f"split: train={sizes['train']} val={sizes['val']} test={sizes['test']}")
    print(f"baseline_mae: {info['baseline_mae']:.3f}")
    print(f"risk_recall_at_5pct: {info['risk_recall_at_5pct']:.3f}")
    try:
        bundle = load_bundle(ARTIFACT_DIR)
    except ArtifactMismatch as exc:
        print(f"artifact: absent（{exc}）")
        print("check: ok（L1 未训练；先跑 python main.py train）")
        return
    if list(bundle.meta["feature_names"]) != list(T1_FEATURES):
        _die("artifact 特征顺序与 T1_FEATURES 不一致")
    print("artifact: ok")
    if FREEZE_PATH.exists():
        try:
            freeze = load_freeze(FREEZE_PATH)
            assert_freeze_matches(
                freeze,
                CHARTER_PATH,
                ARTIFACT_DIR,
                splits.test,
                splits.val,
                bundle,
            )
        except (FreezeError, ArtifactMismatch) as exc:
            _die(f"freeze: {exc}")
        print(f"freeze: ok（{freeze['frozen_at']}）")
    else:
        print("freeze: absent（test 前先 freeze）")
    report_problems = check_report(REPORT_PATH)
    print(f"report: {'ok' if not report_problems else '; '.join(report_problems)}")
    manifest_problems = check_manifest(MANIFEST_PATH, raw, splits, ARTIFACT_DIR)
    print(f"manifest: {'ok' if not manifest_problems else '; '.join(manifest_problems)}")
    if report_problems or manifest_problems:
        _die("交付门未通过：先补报告/复现清单，再跑 deliver")
    print("check: ok")


def _delivery_problems() -> list[str]:
    problems: list[str] = []
    explain = Path("EXPLAIN.md")
    if not explain.exists():
        problems.append("缺少 EXPLAIN.md")
    elif "回填" in explain.read_text(encoding="utf-8"):
        problems.append("EXPLAIN.md 仍有“回填”占位")
    repro_doc = Path("REPRODUCIBILITY.md")
    if not repro_doc.exists():
        problems.append("缺少 REPRODUCIBILITY.md")
    elif "模板" in repro_doc.read_text(encoding="utf-8"):
        problems.append("REPRODUCIBILITY.md 仍是模板")
    checklist = Path("CHECKLIST.md")
    if not checklist.exists():
        problems.append("缺少 CHECKLIST.md")
    elif "G6 本地已签" not in checklist.read_text(encoding="utf-8"):
        problems.append("CHECKLIST.md 未签 G6")
    review = Path("review-record.md")
    if not review.exists():
        problems.append("缺少 review-record.md")
    root = Path(__file__).resolve().parents[4]
    for suffix in ("light", "dark"):
        figure = (
            root / "book" / "assets" / "images" / "ch36" / (f"fig-36-2-importance-{suffix}.svg")
        )
        if not figure.exists():
            problems.append(f"缺少图 36.2：{figure.name}")
    return problems


def cmd_deliver(args: argparse.Namespace) -> None:
    cmd_check(args)
    if not FREEZE_PATH.exists():
        _die("缺少 freeze.json；先 train + freeze")
    if not (REPORT_DIR / "test_run.json").exists():
        _die("test 未运行；交付包不完整，先 freeze + test")
    if not MANIFEST_PATH.exists():
        cmd_repro(argparse.Namespace(check=False))
    raw, splits = load_data(SEED)
    problems = (
        check_report(REPORT_PATH)
        + check_manifest(MANIFEST_PATH, raw, splits, ARTIFACT_DIR)
        + _delivery_problems()
    )
    if problems:
        _die("\n".join(problems))
    print("delivery package:")
    print("[x] CLI: train / predict")
    print("[x] report: REPORT.md")
    print("[x] reproducibility: REPRODUCIBILITY.md + manifest.json")
    print("[x] explainability: EXPLAIN.md + 图 36.2")
    print("[x] review record + CHECKLIST")
    print("[x] test: reports/test_run.json（一次性，CI 不跑）")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 36 章 P1 交付与复盘")
    sub = parser.add_subparsers(dest="command", required=True)

    _p_data = sub.add_parser("data", help="查看原始表与切分")
    _p_data.set_defaults(func=cmd_data)

    _p_train = sub.add_parser("train", help="训练 T1 模型并保存 artifact")
    _p_train.set_defaults(func=cmd_train)

    p_predict = sub.add_parser("predict", help="单条预测")
    p_predict.add_argument("--task", choices=("t1", "t2"), default="t1")
    p_predict.add_argument("--input", required=True)
    p_predict.set_defaults(func=cmd_predict)

    _p_threshold = sub.add_parser("threshold", help="打印 T2 val 阈值")
    _p_threshold.set_defaults(func=cmd_threshold)

    _p_freeze = sub.add_parser("freeze", help="冻结验收线/模型/阈值/test")
    _p_freeze.set_defaults(func=cmd_freeze)

    p_test = sub.add_parser("test", help="test 一次性 T1 评测")
    p_test.add_argument("--rerun", default=None, help="重跑理由；非空才允许")
    p_test.set_defaults(func=cmd_test)

    p_report = sub.add_parser("report", help="生成/校验评测报告")
    p_report.add_argument("--check", action="store_true")
    p_report.set_defaults(func=cmd_report)

    p_repro = sub.add_parser("repro", help="生成/校验复现清单")
    p_repro.add_argument("--check", action="store_true")
    p_repro.set_defaults(func=cmd_repro)

    p_explain = sub.add_parser("explain", help="置换重要性 + 图 36.2")
    p_explain.add_argument("--out", default=None)
    p_explain.set_defaults(func=cmd_explain)

    _p_runs = sub.add_parser("runs", help="打印实验记录")
    _p_runs.set_defaults(func=cmd_runs)

    _p_check = sub.add_parser("check", help="数据/artifact/冻结一致性")
    _p_check.set_defaults(func=cmd_check)

    _p_deliver = sub.add_parser("deliver", help="交付门自检（不跑 test）")
    _p_deliver.set_defaults(func=cmd_deliver)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
