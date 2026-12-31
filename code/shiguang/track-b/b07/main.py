"""b07 命令行入口：pctr / calibrate / auction / budget / check。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
所有读数以本机复跑为准，正文不预填数字。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import auction  # noqa: E402
import budget  # noqa: E402
import calibrate  # noqa: E402
import pctr  # noqa: E402
from data import (  # noqa: E402
    GEN_SEED,
    N_SEGMENTS,
    generate,
    generate_auction_stream,
)

DEFAULT_OUT = BASE / "out"
DATA_NOTE = "合成夹具，不是数据集；只作本机复跑，不用于业务读数、不进入案例圣经"


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def _fit_tables(fixture: Any) -> tuple[pctr.RateTable, pctr.RateTable]:
    """只用 train 段拟合 pCTR/pCVR；pCVR 只在 train 点击样本上拟合。"""
    ctr_table = pctr.fit_ctr(fixture.train_log)
    clicked = [row for row in fixture.train_log if int(row["clicked"]) == 1]
    cvr_table = pctr.fit_cvr(clicked)
    return ctr_table, cvr_table


def _score_split(
    rows: list[dict[str, Any]], ctr_table: pctr.RateTable, cvr_table: pctr.RateTable
) -> list[dict[str, Any]]:
    return pctr.score_rows(rows, ctr_table, cvr_table)


def cmd_pctr(args: argparse.Namespace) -> int:
    fixture = generate()
    ctr_table, cvr_table = _fit_tables(fixture)
    train_scored = _score_split(fixture.train_log, ctr_table, cvr_table)
    calib_scored = _score_split(fixture.calib_log, ctr_table, cvr_table)
    test_scored = _score_split(fixture.test_log, ctr_table, cvr_table)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "最小 pCTR/pCVR 分桶平滑基线（train 拟合；calib/test 只评估）",
        "features": pctr.FEATURE_NAMES,
        "n_train": len(fixture.train_log),
        "n_calib": len(fixture.calib_log),
        "n_test": len(fixture.test_log),
        "pctr": {
            "train": pctr.evaluate_pctr(train_scored),
            "calib": pctr.evaluate_pctr(calib_scored),
            "test": pctr.evaluate_pctr(test_scored),
        },
        "pcvr_clicked_only": {
            "train": pctr.evaluate_pcvr([row for row in train_scored if int(row["clicked"]) == 1]),
            "calib": pctr.evaluate_pcvr([row for row in calib_scored if int(row["clicked"]) == 1]),
            "test": pctr.evaluate_pcvr([row for row in test_scored if int(row["clicked"]) == 1]),
        },
    }
    _emit(payload, args.out)
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    fixture = generate()
    ctr_table, cvr_table = _fit_tables(fixture)
    calib_scored = _score_split(fixture.calib_log, ctr_table, cvr_table)
    test_scored = _score_split(fixture.test_log, ctr_table, cvr_table)
    calib_labels = [int(row["clicked"]) for row in calib_scored]
    calib_raw = [float(row["pctr_raw"]) for row in calib_scored]
    test_labels = [int(row["clicked"]) for row in test_scored]
    test_raw = [float(row["pctr_raw"]) for row in test_scored]
    report = calibrate.compare_calibrators(calib_labels, calib_raw, test_labels, test_raw, n_bins=args.bins)
    best = calibrate.select_business_threshold(calib_labels, report["platt"]["calib_preds"])
    threshold_on_test = calibrate.threshold_cost(test_labels, report["platt"]["test_preds"], best["best"]["threshold"])
    raw_threshold = calibrate.select_business_threshold(calib_labels, calib_raw)
    raw_threshold_on_test = calibrate.threshold_cost(test_labels, test_raw, raw_threshold["best"]["threshold"])
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "原始分 / Platt / Isotonic 校准对照（校准集拟合，测试段只评估一次）",
        "n_bins": args.bins,
        "calib_n": report["calib_n"],
        "test_n": report["test_n"],
        "platt_params": report["platt_params"],
        "isotonic_blocks": report["isotonic_blocks"],
        "summary": {
            name: {
                "calib": {key: value for key, value in report[name]["calib"].items() if key != "bins"},
                "test": {key: value for key, value in report[name]["test"].items() if key != "bins"},
            }
            for name in ("raw", "platt", "isotonic")
        },
        "business_threshold": {
            "cost_assumptions": best["cost_assumptions"],
            "selected_on_calib": best["best"],
            "applied_on_test_platt": threshold_on_test,
            "raw_selected_on_calib": raw_threshold["best"],
            "raw_applied_on_test": raw_threshold_on_test,
        },
        "test_bins": {name: report[name]["test"]["bins"] for name in ("raw", "platt", "isotonic")},
    }
    _emit(payload, args.out)
    return 0


def _candidate_scores_by_request(
    stream: Any,
    ctr_table: pctr.RateTable,
    cvr_table: pctr.RateTable,
    mode: str,
    platt_ctr: calibrate.PlattCalibrator,
    platt_cvr: calibrate.PlattCalibrator,
) -> list[dict[str, Any]]:
    """给每个请求的每个候选算 (pCTR, pCVR)：按候选类目是否匹配分别查表；mode = raw / platt。"""
    prepared: list[dict[str, Any]] = []
    for request in stream.requests:
        page_category = str(request["page_category"])
        rows: list[dict[str, Any]] = []
        for row in request["candidates"]:
            match = 1 if str(row["category"]) == page_category else 0
            raw_pctr = pctr.predict_pctr_pair(ctr_table, str(row["ad_id"]), match)
            raw_pcvr = pctr.predict_pcvr_pair(cvr_table, str(row["ad_id"]), match)
            if mode == "raw":
                pctr_value, pcvr_value = raw_pctr, raw_pcvr
            elif mode == "platt":
                pctr_value = platt_ctr.transform(raw_pctr)
                pcvr_value = platt_cvr.transform(raw_pcvr)
            else:
                raise ValueError(f"未知打分模式：{mode!r}")
            rows.append({**row, "pctr": round(pctr_value, 6), "pcvr": round(pcvr_value, 6)})
        prepared.append({**request, "candidates": rows})
    return prepared


def _auction_summary(requests: list[dict[str, Any]], mechanism: str, reserve_ecpm: float) -> dict[str, Any]:
    """整批请求的拍卖汇总；收入与花费是按预测 pctr/pcvr 折算的期望值，不是真实结算。"""
    revenue = 0.0
    served = 0
    wins: dict[str, int] = {}
    spends: dict[str, float] = {}
    total_ecpm = 0.0
    for request in requests:
        candidates = _to_candidates(request["candidates"])
        outcome = auction.run_auction(candidates, mechanism=mechanism, reserve_ecpm=reserve_ecpm)
        if outcome["winner"] is None:
            continue
        served += 1
        revenue += float(outcome["payment_per_exposure"])
        total_ecpm += float(outcome["ecpm"])
        adv_id = str(outcome["winner_adv_id"])
        spends[adv_id] = spends.get(adv_id, 0.0) + float(outcome["payment_per_exposure"])
        wins[str(outcome["winner"])] = wins.get(str(outcome["winner"]), 0) + 1
    return {
        "mechanism": mechanism,
        "reserve_ecpm": reserve_ecpm,
        "requests": len(requests),
        "served": served,
        "total_revenue": round(revenue, 6),
        "avg_ecpm": round(total_ecpm / served, 6) if served else None,
        "spend_by_advertiser": {key: round(value, 6) for key, value in sorted(spends.items())},
        "winner_counts": dict(sorted(wins.items())),
    }


def _to_candidates(rows: list[dict[str, Any]]) -> list[auction.Candidate]:
    return [
        auction.Candidate(
            ad_id=str(row["ad_id"]),
            adv_id=str(row["adv_id"]),
            billing=str(row["billing"]),
            bid=float(row["bid"]),
            pctr=float(row["pctr"]),
            pcvr=float(row["pcvr"]),
        )
        for row in rows
    ]


def _sample_round(requests: list[dict[str, Any]], mechanism: str, reserve_ecpm: float) -> dict[str, Any]:
    """首个请求这一轮的候选打分、eCPM、赢家与扣费（候选级明细）。"""
    candidates = _to_candidates(requests[0]["candidates"])
    outcome = auction.run_auction(candidates, mechanism=mechanism, reserve_ecpm=reserve_ecpm)
    return {
        "mechanism": mechanism,
        "candidates": [
            {
                "ad_id": item.ad_id,
                "adv_id": item.adv_id,
                "billing": item.billing,
                "bid": item.bid,
                "pctr": round(item.pctr, 6),
                "pcvr": round(item.pcvr, 6),
                "ecpm": round(item.ecpm_value, 4),
            }
            for item in candidates
        ],
        "outcome": outcome,
    }


def _round_records(requests: list[dict[str, Any]], mechanism: str, reserve_ecpm: float) -> list[dict[str, Any]]:
    """逐轮记录：每条请求的赢家、扣费（期望值）、eCPM 与次名 eCPM；用于对照原始分与校准后。"""
    records: list[dict[str, Any]] = []
    for request in requests:
        outcome = auction.run_auction(
            _to_candidates(request["candidates"]), mechanism=mechanism, reserve_ecpm=reserve_ecpm
        )
        records.append(
            {
                "request_id": request["request_id"],
                "segment": request["segment"],
                "winner": outcome["winner"],
                "winner_bid": outcome.get("winner_bid"),
                "payment_per_event": outcome.get("payment_per_event", 0.0),
                "payment_per_exposure": outcome["payment_per_exposure"],
                "ecpm": outcome["ecpm"],
                "runner_up_ecpm": outcome.get("runner_up_ecpm"),
            }
        )
    return records


def _fit_platt_models(
    fixture: Any, ctr_table: pctr.RateTable, cvr_table: pctr.RateTable
) -> tuple[calibrate.PlattCalibrator, calibrate.PlattCalibrator]:
    """在 calib 段拟合 pCTR 与 pCVR 的 Platt 校准器（CVR 只用 calib 点击样本）。"""
    calib_scored = _score_split(fixture.calib_log, ctr_table, cvr_table)
    calib_clicked = [row for row in calib_scored if int(row["clicked"]) == 1]
    platt_ctr = calibrate.fit_platt(
        [int(row["clicked"]) for row in calib_scored], [float(row["pctr_raw"]) for row in calib_scored]
    )
    platt_cvr = calibrate.fit_platt(
        [int(row["converted"]) for row in calib_clicked], [float(row["pcvr_raw"]) for row in calib_clicked]
    )
    return platt_ctr, platt_cvr


def cmd_auction(args: argparse.Namespace) -> int:
    fixture = generate()
    ctr_table, cvr_table = _fit_tables(fixture)
    platt_ctr, platt_cvr = _fit_platt_models(fixture, ctr_table, cvr_table)
    stream = generate_auction_stream()
    raw_requests = _candidate_scores_by_request(stream, ctr_table, cvr_table, "raw", platt_ctr, platt_cvr)
    platt_requests = _candidate_scores_by_request(stream, ctr_table, cvr_table, "platt", platt_ctr, platt_cvr)
    sample_request = raw_requests[0]
    sample_candidates = [
        {
            "ad_id": row["ad_id"],
            "adv_id": row["adv_id"],
            "billing": row["billing"],
            "bid": row["bid"],
            "pctr": row["pctr"],
            "pcvr": row["pcvr"],
            "ecpm": round(auction.ecpm(row["pctr"], row["bid"], row["billing"], row["pcvr"]), 4),
        }
        for row in sample_request["candidates"]
    ]

    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "eCPM 计算与 GFP/GSP（含保留价）对照；原始 pCTR vs Platt 校准后 pCTR",
        "ecpm_formula": {"cpc": "pCTR × bid × 1000", "cpa": "pCTR × pCVR × bid × 1000"},
        "revenue_note": "total_revenue、spend_by_advertiser 与 payment_per_exposure 均按预测 pctr/pcvr 折算的期望值，不是用 clicked/converted 结算的真实收入",
        "sample_request": {
            "request_id": sample_request["request_id"],
            "slot": sample_request["slot"],
            "page_category": sample_request["page_category"],
            "candidates": sample_candidates,
        },
        "sample_auction": {
            "gsp": auction.run_auction(
                _to_candidates(sample_request["candidates"]), mechanism="gsp", reserve_ecpm=args.reserve
            ),
            "gfp": auction.run_auction(
                _to_candidates(sample_request["candidates"]), mechanism="gfp", reserve_ecpm=args.reserve
            ),
        },
        "sample_rounds": {
            "request_id": sample_request["request_id"],
            "raw": {
                "gsp": _sample_round(raw_requests, "gsp", args.reserve),
                "gfp": _sample_round(raw_requests, "gfp", args.reserve),
            },
            "platt": {
                "gsp": _sample_round(platt_requests, "gsp", args.reserve),
                "gfp": _sample_round(platt_requests, "gfp", args.reserve),
            },
        },
        "batch": {
            "raw": {
                "gfp": _auction_summary(raw_requests, "gfp", args.reserve),
                "gsp": _auction_summary(raw_requests, "gsp", args.reserve),
            },
            "platt": {
                "gfp": _auction_summary(platt_requests, "gfp", args.reserve),
                "gsp": _auction_summary(platt_requests, "gsp", args.reserve),
            },
        },
        "rounds_out": None,
        "vcg_note": "VCG 只作机制直觉；本命令不做 VCG 批处理，选做可做单请求小算例",
    }
    if args.rounds_out:
        rounds_payload = {
            "note": DATA_NOTE,
            "seed": GEN_SEED,
            "experiment": "逐轮赢家与扣费明细（按请求顺序；扣费为预测概率折算的期望值）",
            "raw": {
                "gfp": _round_records(raw_requests, "gfp", args.reserve),
                "gsp": _round_records(raw_requests, "gsp", args.reserve),
            },
            "platt": {
                "gfp": _round_records(platt_requests, "gfp", args.reserve),
                "gsp": _round_records(platt_requests, "gsp", args.reserve),
            },
        }
        _write_json(rounds_payload, args.rounds_out)
        payload["rounds_out"] = str(args.rounds_out)
    _emit(payload, args.out)
    return 0


def cmd_budget(args: argparse.Namespace) -> int:
    fixture = generate()
    ctr_table, cvr_table = _fit_tables(fixture)
    platt_ctr, platt_cvr = _fit_platt_models(fixture, ctr_table, cvr_table)
    stream = generate_auction_stream()
    requests = _candidate_scores_by_request(stream, ctr_table, cvr_table, "platt", platt_ctr, platt_cvr)
    plan = budget.build_budget_plan(fixture.advertisers)
    results = {
        strategy: budget.simulate_budget(requests, plan, strategy=strategy, mechanism="gsp", reserve_ecpm=args.reserve)
        for strategy in budget.STRATEGIES
    }
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "预算控制与流量分配对照：greedy / budget_cap / uniform_pacing / freq_cap（GSP，校准后 pCTR/pCVR）",
        "segments": N_SEGMENTS,
        "requests": len(requests),
        "results": results,
    }
    _emit(payload, args.out)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    fixture = generate()
    again = generate()
    ctr_table, cvr_table = _fit_tables(fixture)
    stream = generate_auction_stream(n_requests=200)
    checks = {
        "reproducible": fixture.train_log == again.train_log
        and fixture.calib_log == again.calib_log
        and fixture.test_log == again.test_log,
        "has_ads_and_logs": bool(fixture.ads)
        and bool(fixture.train_log)
        and bool(fixture.calib_log)
        and bool(fixture.test_log),
        "id_prefix_ok": all(str(row["ad_id"]).startswith("AD") for row in fixture.ads)
        and all(str(row["adv_id"]).startswith("ADV") for row in fixture.advertisers)
        and all(str(row["exposure_id"]).startswith("EXP") for row in fixture.logs),
        "splits_disjoint": not (
            {row["exposure_id"] for row in fixture.train_log}
            & ({row["exposure_id"] for row in fixture.calib_log} | {row["exposure_id"] for row in fixture.test_log})
        )
        and not ({row["exposure_id"] for row in fixture.calib_log} & {row["exposure_id"] for row in fixture.test_log}),
        "pctr_in_range": all(
            0.0 <= pctr.predict_pctr(ctr_table, row) <= 1.0 and 0.0 <= pctr.predict_pcvr(cvr_table, row) <= 1.0
            for row in fixture.test_log
        ),
        "features_no_labels": "clicked" not in pctr.FEATURE_NAMES
        and "converted" not in pctr.FEATURE_NAMES
        and "exposure_id" not in pctr.FEATURE_NAMES,
        "auction_stream_ok": bool(stream.requests) and all(len(req["candidates"]) >= 1 for req in stream.requests),
        "ecpm_formula": abs(auction.ecpm(0.05, 1.0, "cpc") - 50.0) < 1e-9
        and abs(auction.ecpm(0.05, 1.0, "cpa", pcvr=0.2) - 10.0) < 1e-9,
        "gsp_payment_not_above_bid": True,
    }
    for request in stream.requests[:20]:
        candidates = [
            auction.Candidate(
                ad_id=str(row["ad_id"]),
                adv_id=str(row["adv_id"]),
                billing=str(row["billing"]),
                bid=float(row["bid"]),
                pctr=float(pctr.predict_pctr_pair(ctr_table, str(row["ad_id"]), 0)),
                pcvr=float(pctr.predict_pcvr_pair(cvr_table, str(row["ad_id"]), 0)),
            )
            for row in request["candidates"]
        ]
        outcome = auction.run_auction(candidates, mechanism="gsp")
        if outcome["winner"] is not None and outcome["payment_per_event"] > outcome["winner_bid"] + 1e-9:
            checks["gsp_payment_not_above_bid"] = False
    payload = {"note": DATA_NOTE, "status": "pass" if all(checks.values()) else "fail", "checks": checks}
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B7 广告算法最小演示（合成夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_p = sub.add_parser("pctr", help="最小 pCTR/pCVR 分桶平滑基线与读数")
    p_p.add_argument("--out", default=str(DEFAULT_OUT / "pctr.json"))
    p_p.set_defaults(func=cmd_pctr)

    c_p = sub.add_parser("calibrate", help="原始分 / Platt / Isotonic 校准对照与业务阈值")
    c_p.add_argument("--bins", type=int, default=10)
    c_p.add_argument("--out", default=str(DEFAULT_OUT / "calibrate.json"))
    c_p.set_defaults(func=cmd_calibrate)

    a_p = sub.add_parser("auction", help="eCPM 与 GFP/GSP（含保留价）对照")
    a_p.add_argument("--reserve", type=float, default=0.0)
    a_p.add_argument("--rounds-out", default=None, help="可选：把逐轮赢家与扣费明细写到该 JSON 文件")
    a_p.add_argument("--out", default=str(DEFAULT_OUT / "auction.json"))
    a_p.set_defaults(func=cmd_auction)

    b_p = sub.add_parser("budget", help="预算控制与流量分配对照")
    b_p.add_argument("--reserve", type=float, default=0.0)
    b_p.add_argument("--out", default=str(DEFAULT_OUT / "budget.json"))
    b_p.set_defaults(func=cmd_budget)

    k_p = sub.add_parser("check", help="自检：可复现、ID 前缀、切分、eCPM 公式与竞价边界")
    k_p.add_argument("--out", default=None)
    k_p.set_defaults(func=cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
