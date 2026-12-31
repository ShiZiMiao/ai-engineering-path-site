"""A minimal Ollama client using only the standard library.

It calls ``POST /api/generate`` with ``stream: true`` and records the time to
the first non-empty chunk (TTFT), the total time, and the final metrics that
Ollama reports (``eval_count``, ``eval_duration``).  HTTP details are in
chapter 23; here the client is a measuring instrument.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


class OllamaError(RuntimeError):
    """Raised when the local server is missing or returns an error."""


@dataclass
class AskResult:
    text: str
    ttft_s: float | None
    total_s: float
    eval_count: int | None
    tpot_s: float | None
    tokens_per_s: float | None
    prompt_eval_count: int | None
    prefill_tokens_per_s: float | None


def ask(
    base_url: str,
    model: str,
    prompt: str,
    max_tokens: int = 64,
    temperature: float = 0.0,
    top_p: float = 1.0,
    top_k: int = 0,
    stop: list[str] | None = None,
    seed: int = 42,
    timeout_s: float = 120.0,
) -> AskResult:
    options: dict[str, object] = {
        "temperature": temperature,
        "top_p": top_p,
        "top_k": top_k,
        "num_predict": max_tokens,
        "seed": seed,
    }
    if stop:
        options["stop"] = stop
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "options": options,
    }
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    ttft: float | None = None
    parts: list[str] = []
    final: dict[str, object] = {}
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            for raw in response:
                line = raw.decode("utf-8").strip()
                if not line:
                    continue
                chunk = json.loads(line)
                error = chunk.get("error")
                if error:
                    raise OllamaError(str(error))
                text = chunk.get("response") or ""
                if text and ttft is None:
                    ttft = time.perf_counter() - start
                parts.append(text)
                if chunk.get("done"):
                    final = chunk
    except urllib.error.URLError as exc:
        raise OllamaError(
            f"无法连接 {base_url}；先确认 `ollama serve` 已启动，或 `ollama --version` 可用。"
        ) from exc

    total = time.perf_counter() - start
    eval_count = _as_int(final.get("eval_count"))
    eval_duration = _as_float(final.get("eval_duration"))
    tokens_per_s = None
    if eval_count and eval_duration and eval_duration > 0:
        tokens_per_s = eval_count / (eval_duration / 1e9)
    prompt_eval_count = _as_int(final.get("prompt_eval_count"))
    prompt_eval_duration = _as_float(final.get("prompt_eval_duration"))
    prefill_tokens_per_s = None
    if prompt_eval_count and prompt_eval_duration and prompt_eval_duration > 0:
        prefill_tokens_per_s = prompt_eval_count / (prompt_eval_duration / 1e9)
    tpot = None
    if ttft is not None and eval_count and eval_count > 1:
        tpot = (total - ttft) / (eval_count - 1)
    return AskResult(
        text="".join(parts),
        ttft_s=ttft,
        total_s=total,
        eval_count=eval_count,
        tpot_s=tpot,
        tokens_per_s=tokens_per_s,
        prompt_eval_count=prompt_eval_count,
        prefill_tokens_per_s=prefill_tokens_per_s,
    )


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return None


def _as_float(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None
