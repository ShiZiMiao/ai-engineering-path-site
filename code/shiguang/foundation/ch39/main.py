"""第 3 章命令行入口。

子命令：
  device-report  当前设备、显存与 CUDA 字段
  vram-budget    四笔账估算；有卡可加 --measure
  bench          CPU/GPU × batch 的 step 时间、吞吐、峰值
  amp-compare    FP32 vs AMP（仅 CUDA）
  grad-accum     梯度累积与真实大 batch 对照
  oom            限流复现 OOM 并按顺序修复（仅 CUDA）
  profile        torch.profiler top-10 表
"""

from __future__ import annotations

import argparse
import csv
import gc
import math
from pathlib import Path

import torch
from data import make_audit_data
from model import build_model, count_parameters
from torch import nn
from train import (
    accumulated_gradients,
    benchmark_config,
    cleanup_cuda,
    make_optimizer,
    profile_config,
    resolve_device,
    set_seed,
    train_accumulated,
    train_step,
)
from vram import estimate_training_bytes

MB = 1024**2


def _parse_batch_sizes(text: str) -> list[int]:
    """解析逗号分隔的 batch 列表；去重、升序、校验正数。"""
    try:
        sizes = sorted({int(part.strip()) for part in text.split(",") if part.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError("batch 列表必须是逗号分隔的整数") from exc
    if not sizes or any(size < 1 for size in sizes):
        raise argparse.ArgumentTypeError("batch 列表必须是非空正整数")
    return sizes


def _fmt_peak(value: object) -> str:
    """把峰值显存格式化为 MB；None 写 n/a。"""
    if value is None:
        return "n/a"
    return f"{float(value):.1f}"


def cmd_device_report(args: argparse.Namespace) -> None:
    """打印当前设备信息；CUDA 不可用时明确列出缺失字段。"""
    del args
    print(f"torch version: {torch.__version__}")
    available = torch.cuda.is_available()
    print(f"cuda available: {available}")
    if not available:
        print("cuda device count: 0")
        print("device: cpu")
        print("GPU fields: n/a (CUDA 不可用)")
        print("CPU 可完成：device-report / vram-budget / bench cpu / grad-accum / profile cpu")
        return
    print(f"cuda device count: {torch.cuda.device_count()}")
    props = torch.cuda.get_device_properties(0)
    print(f"device 0: {props.name}")
    print(f"total memory: {props.total_memory / MB:.0f} MB")
    print(f"capability: {props.major}.{props.minor}")
    print(f"current device: {torch.cuda.current_device()}")


def cmd_vram_budget(args: argparse.Namespace) -> None:
    """打印四笔账估算；--measure 时在 CUDA 上跑一步看峰值。"""
    model = build_model(args.in_dim, args.hidden, args.depth)
    n_params = count_parameters(model)
    activation_dtype = "fp16" if args.amp else "fp32"
    print(
        f"model: in_dim={args.in_dim} hidden={args.hidden} depth={args.depth} params={n_params:,}"
    )
    print(
        f"assumption: param_dtype=fp32 optimizer={args.optimizer} "
        f"activation_dtype={activation_dtype} overhead=15%"
    )
    print("batch  params_MB  grads_MB  optimizer_MB  activations_MB  overhead_MB  total_MB")
    rows: list[dict[str, int]] = []
    for batch_size in args.batch_sizes:
        ledger = estimate_training_bytes(
            n_params,
            batch_size,
            args.hidden,
            args.depth,
            optimizer=args.optimizer,
            activation_dtype=activation_dtype,
        )
        rows.append({"batch_size": batch_size, **ledger})
        print(
            f"{batch_size:5d}  {ledger['params'] / MB:9.1f}  {ledger['grads'] / MB:8.1f}  "
            f"{ledger['optimizer'] / MB:12.1f}  {ledger['activations'] / MB:14.1f}  "
            f"{ledger['overhead'] / MB:11.1f}  {ledger['total'] / MB:8.1f}"
        )
    print("note: 估算不是实测；AMP 只把激活值按低精度算，参数/梯度/优化器状态仍按 FP32。")

    if not args.measure:
        return
    if not torch.cuda.is_available():
        print("measure: skip（CUDA 不可用；无卡只做公式与参数量核对）")
        return
    device = torch.device("cuda")
    batch_size = args.batch_sizes[0]
    set_seed(args.seed)
    model = build_model(args.in_dim, args.hidden, args.depth).to(device)
    optimizer = make_optimizer(model, args.optimizer, 1e-3)
    loss_fn = nn.BCEWithLogitsLoss()
    x, y = make_audit_data(batch_size, args.in_dim, args.seed)
    x, y = x.to(device), y.to(device)
    torch.cuda.reset_peak_memory_stats()
    train_step(model, x, y, optimizer, loss_fn, device, amp=args.amp)
    measured = torch.cuda.max_memory_allocated() / MB
    estimate = rows[0]["total"] / MB
    print(f"measure: batch={batch_size} max_memory_allocated={measured:.1f} MB")
    print(f"estimate={estimate:.1f} MB  delta={measured - estimate:+.1f} MB")
    print("note: 差额来自模型对象、optimizer 状态、临时缓冲区与分配器保留。")
    del model, optimizer
    cleanup_cuda()


def cmd_bench(args: argparse.Namespace) -> None:
    """按 batch 列表跑 benchmark，打印 CSV；可选写文件。"""
    device = resolve_device(args.device)
    x, y = make_audit_data(args.samples, args.in_dim, args.seed)
    print("device,batch,amp,step_ms,samples_per_s,peak_mem_mb,status")
    rows: list[dict[str, object]] = []
    for batch_size in args.batch_sizes:
        if batch_size > args.samples:
            rows.append(
                {
                    "device": device.type,
                    "batch_size": batch_size,
                    "amp": False,
                    "step_ms": None,
                    "samples_per_s": None,
                    "peak_mem_mb": None,
                    "loss": None,
                    "status": "skipped",
                }
            )
            print(f"{device.type},{batch_size},n/a,n/a,n/a,n/a,skipped(batch>samples)")
            continue
        try:
            set_seed(args.seed)
            row = benchmark_config(
                lambda: build_model(args.in_dim, args.hidden, args.depth),
                x,
                y,
                device,
                batch_size=batch_size,
                steps=args.steps,
                warmup=args.warmup,
                amp=args.amp,
                lr=args.lr,
            )
        except torch.cuda.OutOfMemoryError:
            rows.append(
                {
                    "device": device.type,
                    "batch_size": batch_size,
                    "amp": args.amp,
                    "step_ms": None,
                    "samples_per_s": None,
                    "peak_mem_mb": None,
                    "loss": None,
                    "status": "oom",
                }
            )
            print(f"{device.type},{batch_size},n/a,n/a,n/a,n/a,oom")
            cleanup_cuda()
            continue
        row["status"] = "ok"
        rows.append(row)
        print(
            f"{row['device']},{row['batch_size']},{row['amp']},"
            f"{float(row['step_ms']):.3f},{float(row['samples_per_s']):.1f},"
            f"{_fmt_peak(row['peak_mem_mb'])},ok"
        )
    if args.csv is not None:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "device",
                    "batch",
                    "amp",
                    "step_ms",
                    "samples_per_s",
                    "peak_mem_mb",
                    "status",
                ],
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows([{**row, "batch": row["batch_size"]} for row in rows])
        print(f"wrote: {args.csv}")


def cmd_amp_compare(args: argparse.Namespace) -> None:
    """对比 FP32 与 AMP 的 step 时间、峰值与 loss；仅 CUDA。"""
    if not torch.cuda.is_available():
        print("skip: CUDA 不可用；AMP 实测需要 GPU。")
        print("无卡读代码 + 解释预期即可，不阻塞 L2。")
        return
    device = torch.device("cuda")
    x, y = make_audit_data(args.samples, args.in_dim, args.seed)
    for amp in (False, True):
        set_seed(args.seed)
        row = benchmark_config(
            lambda: build_model(args.in_dim, args.hidden, args.depth),
            x,
            y,
            device,
            batch_size=args.batch_size,
            steps=args.steps,
            warmup=args.warmup,
            amp=amp,
            lr=args.lr,
        )
        print(
            f"amp={row['amp']}  step_ms={float(row['step_ms']):.3f}  "
            f"peak_MB={_fmt_peak(row['peak_mem_mb'])}  loss={float(row['loss']):.4f}"
        )
    print("note: AMP 省的是激活值/部分计算；参数/梯度/优化器状态通常仍是 FP32。")


def cmd_grad_accum(args: argparse.Namespace) -> None:
    """比较 micro×accum 与真实大 batch 的梯度是否一致。"""
    device = resolve_device(args.device)
    if args.micro_batch < 1 or args.accum < 1 or args.samples < 1:
        raise SystemExit("micro-batch/accum/samples 必须 >= 1")
    if args.samples % (args.micro_batch * args.accum) != 0:
        raise SystemExit("样本数必须能被 micro_batch * accum 整除")
    x, y = make_audit_data(args.samples, args.in_dim, args.seed)
    n_compare = args.micro_batch * args.accum
    x_cmp, y_cmp = x[:n_compare], y[:n_compare]
    set_seed(args.seed)
    model_large = build_model(args.in_dim, args.hidden, args.depth).to(device)
    model_accum = build_model(args.in_dim, args.hidden, args.depth).to(device)
    model_accum.load_state_dict(model_large.state_dict())
    loss_fn = nn.BCEWithLogitsLoss()

    grads_large = accumulated_gradients(
        model_large,
        x_cmp,
        y_cmp,
        loss_fn,
        device,
        batch_size=n_compare,
        accum_steps=1,
    )
    grads_accum = accumulated_gradients(
        model_accum,
        x_cmp,
        y_cmp,
        loss_fn,
        device,
        batch_size=args.micro_batch,
        accum_steps=args.accum,
        zero_grad_each_micro=(args.bug == "zero-grad"),
    )

    diffs = [
        float((left - right).abs().max().item())
        for left, right in zip(grads_large, grads_accum, strict=True)
    ]
    max_diff = max(diffs)
    print(
        f"large_batch={args.micro_batch * args.accum}  micro_batch={args.micro_batch}  "
        f"accum={args.accum}  bug={args.bug}  grad_max_abs_diff={max_diff:.3e}"
    )
    if max_diff < 1e-4:
        print("PASS: 梯度一致（float32 求和顺序差异可忽略）")
    else:
        print("FAIL: 先查 loss 是否除以 accum、zero_grad 位置与数据顺序")
        raise SystemExit(1)


def _print_oom_checklist() -> None:
    """打印 OOM 排查顺序，供触发/不可用两种分支共用。"""
    print("排查顺序：1) 减 batch/序列长度；2) AMP；3) 梯度累积；4) 释放中间量；")
    print("          5) activation checkpointing；6) 碎片/allocator；7) 重启进程。")


def cmd_oom(args: argparse.Namespace) -> None:
    """用 set_per_process_memory_fraction 限流，安全复现并修复 OOM。"""
    if not torch.cuda.is_available():
        print("skip: CUDA 不可用；OOM 演示只在 GPU 分支。")
        print("无卡读代码 + 解释排查顺序即可，不阻塞 L2。")
        return
    device = torch.device("cuda")
    total_mb = torch.cuda.get_device_properties(0).total_memory / MB
    cap_mb = min(args.cap_mb, int(total_mb * 0.9))
    if cap_mb < 64:
        raise SystemExit("--cap-mb 太小；至少给 64 MB，并确保能装下模型状态")
    fraction = cap_mb / total_mb
    limited = True
    try:
        torch.cuda.set_per_process_memory_fraction(fraction, 0)
    except (AttributeError, RuntimeError) as exc:
        limited = False
        print(
            "set_per_process_memory_fraction 不可用"
            f"（{type(exc).__name__}）；跳过 OOM 触发，不做不受限分配。"
        )
    print(f"cap={cap_mb:.0f} MB / total={total_mb:.0f} MB  fraction={fraction:.2f}")

    loss_fn = nn.BCEWithLogitsLoss()
    set_seed(args.seed)
    if limited:
        model = build_model(args.in_dim, args.hidden, args.depth).to(device)
        optimizer = make_optimizer(model, "adam", 1e-3)
        try:
            oom_batch = max(args.batch_size, 32768)
            xb = torch.randn(oom_batch, args.in_dim, device=device)
            yb = (torch.rand(oom_batch, 1, device=device) > 0.5).float()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            print(f"未触发 OOM：batch={oom_batch} 仍在限流内；改用受控大张量触发。")
            del xb, yb, loss
            gc.collect()
            torch.cuda.empty_cache()
            hog = torch.empty(int(cap_mb * 2.0 * MB), dtype=torch.uint8, device=device)
            del hog
        except torch.cuda.OutOfMemoryError as exc:
            first_line = str(exc).splitlines()[0] if str(exc) else "CUDA out of memory"
            print(f"OOM captured: {first_line}")
            _print_oom_checklist()
            cleanup_cuda()
        finally:
            torch.cuda.set_per_process_memory_fraction(1.0, 0)
        del model, optimizer
        cleanup_cuda()
    else:
        _print_oom_checklist()
        print("skip: API 不可用，未触发 OOM；仍跑修复分支，不做限流。")

    set_seed(args.seed)
    model = build_model(args.in_dim, args.hidden, args.depth).to(device)
    optimizer = make_optimizer(model, "adam", 1e-3)
    x_fix, y_fix = make_audit_data(256, args.in_dim, args.seed)
    torch.cuda.reset_peak_memory_stats()
    try:
        loss = train_accumulated(
            model,
            x_fix,
            y_fix,
            optimizer,
            loss_fn,
            device,
            batch_size=64,
            accum_steps=4,
            amp=True,
        )
    except torch.cuda.OutOfMemoryError:
        print("FAIL: 修复配置仍 OOM")
        raise SystemExit(1)
    fixed_peak = torch.cuda.max_memory_allocated() / MB
    if not math.isfinite(loss) or (limited and fixed_peak > cap_mb):
        print(f"FAIL: loss={loss} peak={fixed_peak:.1f} MB cap={cap_mb:.0f} MB")
        raise SystemExit(1)
    cap_note = f"<= cap={cap_mb:.0f} MB" if limited else "(API 不可用，未限流)"
    print(
        f"PASS: micro_batch=64 accum=4 amp=True loss={loss:.4f} peak={fixed_peak:.1f} MB {cap_note}"
    )
    del model, optimizer
    cleanup_cuda()


def cmd_profile(args: argparse.Namespace) -> None:
    """打印 torch.profiler 的 top-10 表。"""
    device = resolve_device(args.device)
    x, y = make_audit_data(args.samples, args.in_dim, args.seed)
    set_seed(args.seed)
    table = profile_config(
        lambda: build_model(args.in_dim, args.hidden, args.depth),
        x,
        y,
        device,
        batch_size=args.batch_size,
        steps=args.steps,
        amp=args.amp,
    )
    print(table)
    print("note: 看 top self time；GPU 的 H2D 拷贝与 kernel 时间需 CUDA 列。")


def _add_model_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--in-dim", type=int, default=64)
    parser.add_argument("--hidden", type=int, default=1024)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--seed", type=int, default=303)


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数。"""
    parser = argparse.ArgumentParser(description="第 3 章：GPU 与显存基础")
    sub = parser.add_subparsers(dest="command", required=True)

    report_p = sub.add_parser("device-report", help="设备与显存读数")
    report_p.set_defaults(func=cmd_device_report)

    budget_p = sub.add_parser("vram-budget", help="四笔主账估算")
    _add_model_args(budget_p)
    budget_p.add_argument("--batch-sizes", type=_parse_batch_sizes, default=[8, 128, 512])
    budget_p.add_argument("--optimizer", choices=["adam", "sgd"], default="adam")
    budget_p.add_argument("--amp", action="store_true", help="激活值按 FP16 估算")
    budget_p.add_argument("--measure", action="store_true", help="CUDA 上跑一步看峰值")
    budget_p.set_defaults(func=cmd_vram_budget)

    bench_p = sub.add_parser("bench", help="CPU/GPU × batch 吞吐与峰值")
    _add_model_args(bench_p)
    bench_p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    bench_p.add_argument("--batch-sizes", type=_parse_batch_sizes, default=[8, 32, 128])
    bench_p.add_argument("--samples", type=int, default=4096)
    bench_p.add_argument("--steps", type=int, default=20)
    bench_p.add_argument("--warmup", type=int, default=5)
    bench_p.add_argument("--amp", action="store_true")
    bench_p.add_argument("--lr", type=float, default=1e-3)
    bench_p.add_argument("--csv", type=Path, default=None)
    bench_p.set_defaults(func=cmd_bench)

    amp_p = sub.add_parser("amp-compare", help="FP32 vs AMP（仅 CUDA）")
    _add_model_args(amp_p)
    amp_p.add_argument("--batch-size", type=int, default=128)
    amp_p.add_argument("--samples", type=int, default=4096)
    amp_p.add_argument("--steps", type=int, default=20)
    amp_p.add_argument("--warmup", type=int, default=5)
    amp_p.add_argument("--lr", type=float, default=1e-3)
    amp_p.set_defaults(func=cmd_amp_compare)

    accum_p = sub.add_parser("grad-accum", help="梯度累积与真实大 batch 对照")
    _add_model_args(accum_p)
    accum_p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    accum_p.add_argument("--micro-batch", type=int, default=8)
    accum_p.add_argument("--accum", type=int, default=4)
    accum_p.add_argument("--samples", type=int, default=256)
    accum_p.add_argument("--bug", choices=["none", "zero-grad"], default="none")
    accum_p.set_defaults(func=cmd_grad_accum)

    oom_p = sub.add_parser("oom", help="限流复现 OOM 并修复（仅 CUDA）")
    _add_model_args(oom_p)
    oom_p.add_argument("--cap-mb", type=int, default=512)
    oom_p.add_argument("--batch-size", type=int, default=32768)
    oom_p.set_defaults(func=cmd_oom)

    profile_p = sub.add_parser("profile", help="torch.profiler top-10 表")
    _add_model_args(profile_p)
    profile_p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    profile_p.add_argument("--batch-size", type=int, default=128)
    profile_p.add_argument("--samples", type=int, default=4096)
    profile_p.add_argument("--steps", type=int, default=5)
    profile_p.add_argument("--amp", action="store_true")
    profile_p.set_defaults(func=cmd_profile)

    return parser


def main() -> None:
    """入口。"""
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
