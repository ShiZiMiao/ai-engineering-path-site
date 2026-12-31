"""CPU time and memory accounting for chapter 21 sampling."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

from config import ARTIFACTS_DIR, EVAL, RESULTS_DIR, SEEDS
from diffusion import generate, make_schedule
from prompt import condition_indices, parse_prompt
from train import load_model


def peak_rss_mb() -> float | None:
    """Return peak working set in MiB, or None if the platform probe fails."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            psapi = ctypes.WinDLL("psapi")
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(ProcessMemoryCounters),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            if not psapi.GetProcessMemoryInfo(
                kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
            ):
                return None
            return counters.PeakWorkingSetSize / (1024 * 1024)
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return usage / (1024 * 1024)
        return usage / 1024
    except Exception:
        return None


def run_cost(
    steps_list: list[int] | None = None,
    n: int = EVAL["samples_per_prompt"],
    seed: int = SEEDS["sample"],
    sampler: str = "auto",
    model_path: Path = ARTIFACTS_DIR / "model.pt",
    results_dir: Path = RESULTS_DIR,
) -> dict[str, Any]:
    """Measure sampling seconds and peak memory for one prompt.

    L2 uses ``steps_list=[200]`` with DDPM. Fewer steps use DDIM (L3/optional);
    DDPM and DDIM numbers are not directly comparable.
    """
    steps_list = steps_list or [200]
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    model, checkpoint = load_model(model_path)
    schedule = make_schedule(**checkpoint["diffusion"])
    total_steps = len(schedule["betas"])
    condition = condition_indices(parse_prompt("红色的包，白色背景"))
    rows = []
    for steps in steps_list:
        chosen = "ddpm" if steps == total_steps else "ddim"
        if sampler != "auto":
            chosen = sampler
        if chosen == "ddpm" and steps != total_steps:
            raise ValueError(f"ddpm needs steps={total_steps}; use sampler=ddim")
        started = time.perf_counter()
        generate(
            model,
            condition,
            n=n,
            steps=steps,
            cfg_scale=1.0,
            seed=seed,
            schedule=schedule,
            sampler=chosen,
        )
        seconds = time.perf_counter() - started
        rows.append(
            {
                "steps": steps,
                "sampler": chosen,
                "n": n,
                "seconds": seconds,
                "seconds_per_step": seconds / steps,
                "seconds_per_image": seconds / n,
                "seconds_per_1000": seconds / n * 1000,
            }
        )
    train_path = results_dir / "train.json"
    train = json.loads(train_path.read_text(encoding="utf-8")) if train_path.exists() else None
    payload = {
        "n": n,
        "seed": seed,
        "rows": rows,
        "train": train,
        "peak_rss_mb": peak_rss_mb(),
        "note": (
            "CPU wall-clock on the local machine; no GPU numbers. "
            "DDPM 200 is the L2 path; DDIM 20/50/100 are L3/optional and not directly comparable."
        ),
    }
    (results_dir / "cost.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return payload
