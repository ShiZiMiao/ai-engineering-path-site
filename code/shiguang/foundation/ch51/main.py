"""Command line entry point for the chapter 15 inference experiments."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import batchlab
import costs
import kvlab
import localclient
import quantlab

BASE = Path(__file__).resolve().parent
DEFAULT_BENCH = BASE / "configs" / "bench.json"
DEFAULT_COST = BASE / "configs" / "cost.json"
EXAMPLE_COST = BASE / "configs" / "cost.example.json"
RESULTS = BASE / "results"

LOGGER = logging.getLogger("ch15")


def load_config(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_int_list(text: str) -> list[int]:
    values = [int(part) for part in text.replace(" ", "").split(",") if part]
    if not values:
        raise argparse.ArgumentTypeError("需要一个逗号分隔的整数列表，例如 64,128")
    return values


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    value = config.get(name)
    if not isinstance(value, dict):
        raise ValueError(f"config section {name!r} must be an object")
    return value


def _number(section: dict[str, object], key: str) -> float:
    value = section.get(key)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{key} must be a number, got {value!r}")
    return float(value)


def cmd_kv(args: argparse.Namespace) -> int:
    rows, identical = kvlab.run(args.lengths, seed=args.seed)
    print(
        "T    positions(no cache, max)  positions(cache)  total(no cache)  total(cache)  ratio  no_cache_ms  cache_ms"
    )
    for row in rows:
        print(
            f"{row.length:<5}{row.uncached_positions:>25}{row.cached_positions:>18}"
            f"{row.uncached_total:>17}{row.cached_total:>13}{row.ratio:>8.1f}"
            f"{row.uncached_ms:>13.1f}{row.cached_ms:>10.1f}"
        )
    print(f"cache 前后输出一致: {identical}")
    print("说明：计数只含 decode，不含 prefill；小 T 的墙钟受 Python 开销影响，cache 可能更慢。")
    example = kvlab.kv_bytes(layers=24, d_model=896, seq=2048, batch=1, bytes_per_value=2)
    print(f"示例 KV 显存（24 层、d=896、2048 tokens、batch=1、fp16）: {example / 1024**2:.1f} MiB")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    rows = batchlab.run(
        count=args.requests,
        rate_per_s=args.rate,
        batch_sizes=args.batch_sizes,
        seed=args.seed,
    )
    print("max_batch  capacity(req/s)  throughput(tok/s)  p50_s  p95_s  mean_s  max_active")
    for row in rows:
        print(
            f"{row.max_batch:<11}{row.capacity_per_s:>16.2f}{row.throughput_tokens_per_s:>19.1f}"
            f"{row.p50_s:>8.2f}{row.p95_s:>7.2f}{row.mean_s:>8.2f}{row.max_active:>12}"
        )
    print(
        "说明：模型只模拟 decode 阶段；数字是本机确定性模拟输出（固定 seed 可复现），非引擎实测。"
    )
    return 0


def cmd_quant(args: argparse.Namespace) -> int:
    rows = quantlab.run(bits_list=args.bits, size=args.size, seed=args.seed)
    print("bits  bytes/param  0.5B_GB  7B_GB  rel_error  cosine_out")
    for row in rows:
        print(
            f"{row.bits:<6}{row.bytes_per_param:>11.1f}"
            f"{quantlab.size_gb(0.5e9, row.bits):>10.2f}"
            f"{quantlab.size_gb(7e9, row.bits):>7.2f}"
            f"{row.rel_error:>11.4f}{row.cosine:>8.4f}"
        )
    print("说明：per-channel 对称量化，示例矩阵设计值；真实格式（GGUF/GPTQ/AWQ）另有权衡。")
    return 0


def _client_settings(args: argparse.Namespace, config: dict[str, object]) -> tuple[str, str]:
    base_url = args.base_url or str(config["base_url"])
    model = args.model or str(config["model"])
    return base_url, model


def cmd_ask(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    base_url, model = _client_settings(args, config)
    try:
        result = localclient.ask(
            base_url=base_url,
            model=model,
            prompt=args.prompt,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            top_p=args.top_p,
            top_k=args.top_k,
            stop=args.stop,
            seed=args.seed,
            timeout_s=args.timeout,
        )
    except localclient.OllamaError as exc:
        LOGGER.error("%s", exc)
        LOGGER.error(
            "离线检查请先跑 `python main.py kv`、`python main.py batch`、`python main.py quant`。"
        )
        return 1
    print(
        json.dumps(
            {
                "model": model,
                "text": result.text,
                "eval_count": result.eval_count,
                "prompt_eval_count": result.prompt_eval_count,
                "ttft_s": None if result.ttft_s is None else round(result.ttft_s, 3),
                "total_s": round(result.total_s, 3),
                "tpot_s": None if result.tpot_s is None else round(result.tpot_s, 4),
                "tokens_per_s": None
                if result.tokens_per_s is None
                else round(result.tokens_per_s, 2),
                "prefill_tokens_per_s": None
                if result.prefill_tokens_per_s is None
                else round(result.prefill_tokens_per_s, 2),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _p50_p95(values: list[float]) -> tuple[float, float]:
    return batchlab.percentile(values, 50), batchlab.percentile(values, 95)


def _bench_value(
    args: argparse.Namespace, config: dict[str, object], key: str, default: object
) -> object:
    value = getattr(args, key)
    if value is not None:
        return value
    return config.get(key, default)


def cmd_bench(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    base_url, model = _client_settings(args, config)
    prompts = config.get("prompts")
    if not isinstance(prompts, list) or not prompts:
        raise ValueError("bench config needs a non-empty 'prompts' list")
    repeats = int(_bench_value(args, config, "repeats", 5))
    warmup = int(_bench_value(args, config, "warmup", 2))
    max_tokens = int(_bench_value(args, config, "max_tokens", 64))
    temperature = float(_bench_value(args, config, "temperature", 0.0))
    top_p = float(_bench_value(args, config, "top_p", 1.0))
    top_k = int(_bench_value(args, config, "top_k", 0))
    stop_raw = _bench_value(args, config, "stop", None)
    stop = [str(item) for item in stop_raw] if isinstance(stop_raw, list) else None
    seed = int(_bench_value(args, config, "seed", 42))
    rows: list[dict[str, object]] = []
    if warmup > 0:
        first = prompts[0]
        try:
            for _ in range(warmup):
                localclient.ask(
                    base_url=base_url,
                    model=model,
                    prompt=str(first["prompt"]),
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    top_k=top_k,
                    stop=stop,
                    seed=seed,
                    timeout_s=args.timeout,
                )
        except localclient.OllamaError as exc:
            LOGGER.error("%s", exc)
            return 1
    for prompt in prompts:
        for repeat in range(repeats):
            try:
                result = localclient.ask(
                    base_url=base_url,
                    model=model,
                    prompt=str(prompt["prompt"]),
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    top_k=top_k,
                    stop=stop,
                    seed=seed,
                    timeout_s=args.timeout,
                )
            except localclient.OllamaError as exc:
                LOGGER.error("%s", exc)
                return 1
            rows.append(
                {
                    "prompt_id": prompt["prompt_id"],
                    "repeat": repeat,
                    "ttft_s": result.ttft_s,
                    "tpot_s": result.tpot_s,
                    "tokens_per_s": result.tokens_per_s,
                    "eval_count": result.eval_count,
                    "prompt_eval_count": result.prompt_eval_count,
                    "prefill_tokens_per_s": result.prefill_tokens_per_s,
                    "total_s": result.total_s,
                }
            )
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    groups = {
        "ttft": [float(r["ttft_s"]) for r in rows if r["ttft_s"] is not None],
        "tpot": [float(r["tpot_s"]) for r in rows if r["tpot_s"] is not None],
        "tok_s": [float(r["tokens_per_s"]) for r in rows if r["tokens_per_s"] is not None],
        "prefill": [
            float(r["prefill_tokens_per_s"]) for r in rows if r["prefill_tokens_per_s"] is not None
        ],
    }
    print(f"model={model}  n={len(rows)}  repeats={repeats}")
    print("metric  p50  p95  n")
    for name, values in groups.items():
        if values:
            p50, p95 = _p50_p95(values)
            print(f"{name:<8}{p50:>8.3f}{p95:>8.3f}{len(values):>5}")
        else:
            print(f"{name:<8}{'—':>8}{'—':>8}{0:>5}")
    print(f"结果写入 {out}")
    print("说明：单机单用户读数，不是生产容量；质量评测见第 14 章。")
    return 0


def cmd_cost(args: argparse.Namespace) -> int:
    path = EXAMPLE_COST if args.example else Path(args.config)
    config = load_config(path)
    api = _section(config, "api")
    local = _section(config, "local")
    workload_raw = _section(config, "workload")
    if not args.example and any(
        api.get(key) is None for key in ("price_in_per_1m", "price_out_per_1m")
    ):
        raise ValueError(
            "configs/cost.json 里有空价格；先填入，或用 `python main.py cost --example`。"
        )
    if not args.example and any(
        local.get(key) is None
        for key in ("machine_hour_price", "tokens_per_s", "prefill_tokens_per_s")
    ):
        raise ValueError(
            "configs/cost.json 里有空机时参数；先填入，或用 `python main.py cost --example`。"
        )
    workload = {key: _number(workload_raw, key) for key in workload_raw}
    summary = costs.summarize(
        workload=workload,
        price_in_per_1m=_number(api, "price_in_per_1m"),
        price_out_per_1m=_number(api, "price_out_per_1m"),
        machine_hour_price=_number(local, "machine_hour_price"),
        tokens_per_s=_number(local, "tokens_per_s"),
        prefill_tokens_per_s=_number(local, "prefill_tokens_per_s"),
    )
    currency = str(config.get("currency", "元"))
    source_note = "示例参数，不是报价" if args.example else "你填入的参数"
    print(f"参数来源: {path.name}（{source_note}）")
    print(f"本地 decode-only: {summary['local_per_1m']:.1f} {currency}/1M 输出 tokens")
    print(f"一次 240 条评测（API，输入+输出）: {summary['api_eval_run']:.2f} {currency}")
    print(
        f"一次 240 条评测（本地，prefill+decode）: {summary['eval_local_s']:.0f} 秒"
        f"（{summary['eval_local_s'] / 60:.0f} 分钟）"
    )
    print(
        f"日账: API {summary['api_daily']:.2f} {currency}；"
        f"本地机时 {summary['local_daily']:.2f} {currency}（{summary['local_hours']:.2f} 小时，含 prefill）"
    )
    return 0


def cmd_all(args: argparse.Namespace) -> int:
    if args.smoke:
        kv_args = argparse.Namespace(lengths=[64, 128], seed=1503)
        batch_args = argparse.Namespace(requests=60, rate=3.0, batch_sizes=[1, 4], seed=1502)
        quant_args = argparse.Namespace(bits=[8, 4], size=64, seed=1504)
    else:
        kv_args = argparse.Namespace(lengths=[64, 128, 256, 512], seed=1503)
        batch_args = argparse.Namespace(requests=120, rate=3.0, batch_sizes=[1, 2, 4, 8], seed=1502)
        quant_args = argparse.Namespace(bits=[8, 4], size=256, seed=1504)
    for handler, sub_args in (
        (cmd_kv, kv_args),
        (cmd_batch, batch_args),
        (cmd_quant, quant_args),
    ):
        code = handler(sub_args)
        if code:
            return code
    cost_args = argparse.Namespace(config=str(DEFAULT_COST), example=True)
    return cmd_cost(cost_args)


def cmd_report(args: argparse.Namespace) -> int:
    for path in (DEFAULT_BENCH, DEFAULT_COST, EXAMPLE_COST, RESULTS / "bench.jsonl"):
        print(f"{path.relative_to(BASE)}: {'present' if path.exists() else 'missing'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chapter 15 inference experiments")
    subparsers = parser.add_subparsers(dest="command", required=True)

    kv = subparsers.add_parser("kv", help="compare attention with and without KV cache")
    kv.add_argument("--lengths", type=parse_int_list, default=[64, 128, 256, 512])
    kv.add_argument("--seed", type=int, default=1503)
    kv.set_defaults(handler=cmd_kv, smoke=False)

    batch = subparsers.add_parser("batch", help="simulate continuous batching")
    batch.add_argument("--requests", type=int, default=120)
    batch.add_argument("--rate", type=float, default=3.0)
    batch.add_argument("--batch-sizes", type=parse_int_list, default=[1, 2, 4, 8])
    batch.add_argument("--seed", type=int, default=1502)
    batch.set_defaults(handler=cmd_batch, smoke=False)

    quant = subparsers.add_parser("quant", help="per-channel int8/int4 quantization")
    quant.add_argument("--bits", type=parse_int_list, default=[8, 4])
    quant.add_argument("--size", type=int, default=256)
    quant.add_argument("--seed", type=int, default=1504)
    quant.set_defaults(handler=cmd_quant, smoke=False)

    ask = subparsers.add_parser("ask", help="one prompt against a local Ollama server")
    ask.add_argument("--prompt", required=True)
    ask.add_argument("--config", type=Path, default=DEFAULT_BENCH)
    ask.add_argument("--base-url", default=None)
    ask.add_argument("--model", default=None)
    ask.add_argument("--max-tokens", type=int, default=64)
    ask.add_argument("--temperature", type=float, default=0.0)
    ask.add_argument("--top-p", type=float, default=1.0)
    ask.add_argument("--top-k", type=int, default=0)
    ask.add_argument("--stop", action="append", default=None, help="stop string; repeatable")
    ask.add_argument("--seed", type=int, default=42)
    ask.add_argument("--timeout", type=float, default=120.0)
    ask.set_defaults(handler=cmd_ask, smoke=False)

    bench = subparsers.add_parser(
        "bench", help="repeat the fixed prompt set and report percentiles"
    )
    bench.add_argument("--config", type=Path, default=DEFAULT_BENCH)
    bench.add_argument("--base-url", default=None)
    bench.add_argument("--model", default=None)
    bench.add_argument("--repeats", type=int, default=None)
    bench.add_argument("--warmup", type=int, default=None)
    bench.add_argument("--max-tokens", type=int, default=None)
    bench.add_argument("--temperature", type=float, default=None)
    bench.add_argument("--top-p", type=float, default=None)
    bench.add_argument("--top-k", type=int, default=None)
    bench.add_argument("--stop", action="append", default=None, help="stop string; repeatable")
    bench.add_argument("--seed", type=int, default=None)
    bench.add_argument("--timeout", type=float, default=120.0)
    bench.add_argument("--out", type=Path, default=RESULTS / "bench.jsonl")
    bench.set_defaults(handler=cmd_bench, smoke=False)

    cost = subparsers.add_parser("cost", help="compute $/1M tokens and a daily bill")
    cost.add_argument("--config", type=Path, default=DEFAULT_COST)
    cost.add_argument("--example", action="store_true", help="use configs/cost.example.json")
    cost.set_defaults(handler=cmd_cost, smoke=False)

    all_cmd = subparsers.add_parser("all", help="run the offline labs and the example cost table")
    all_cmd.add_argument("--smoke", action="store_true")
    all_cmd.set_defaults(handler=cmd_all)

    report = subparsers.add_parser("report", help="show which artifacts exist")
    report.set_defaults(handler=cmd_report, smoke=False)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        LOGGER.error("%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
