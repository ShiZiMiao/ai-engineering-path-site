"""A10 批处理：把能等的请求合起来，隔离部分失败，汇总用量与延迟。

口径：
- mode=batch 的离线任务可进批；mode=interactive 的交互请求不进批队列；
- 按到达顺序与 max_batch_size 切批；max_wait_ms 记入批延迟；
- 逐项执行；单项失败只标记该项 ok=false，不拖垮整批；失败项有限重试；
- 汇总 usage_tokens 与 latency_ms；processing_ms 取批内最大单项延迟（简化口径）；
- 批前缓存命中由调用方以 cache_hit_ids 注入（本模块不直接读缓存）；
- batch_status：ok（有成功项）/ failed（整批全失败）/ empty（空批）。
"""

from __future__ import annotations

from dataclasses import dataclass


class BatchError(ValueError):
    """批处理配置非法。"""


@dataclass(frozen=True)
class BatchConfig:
    max_batch_size: int = 3
    max_wait_ms: int = 500
    max_retries: int = 1


@dataclass(frozen=True)
class BatchJob:
    job_id: str
    mode: str  # "batch" | "interactive"
    task: str
    prompt: str
    fail: bool = False


@dataclass(frozen=True)
class JobResult:
    job_id: str
    ok: bool
    text: str
    usage_tokens: int
    latency_ms: int
    attempts: int
    error: str = ""


@dataclass(frozen=True)
class BatchResult:
    batch_index: int
    results: tuple[JobResult, ...]
    ok_count: int
    fail_count: int
    usage_tokens: int
    processing_ms: int
    wait_ms: int

    @property
    def total_ms(self) -> int:
        return self.wait_ms + self.processing_ms

    @property
    def batch_status(self) -> str:
        """ok（有成功项）/ failed（整批全失败）/ empty（空批）。"""
        if not self.results:
            return "empty"
        return "ok" if self.ok_count > 0 else "failed"


def validate_batch_config(config: BatchConfig) -> None:
    if config.max_batch_size <= 0:
        raise BatchError("max_batch_size 必须大于 0")
    if config.max_wait_ms < 0:
        raise BatchError("max_wait_ms 不能为负")
    if config.max_retries < 0:
        raise BatchError("max_retries 不能为负")


def group_batches(
    jobs: list[BatchJob], config: BatchConfig
) -> tuple[list[list[BatchJob]], list[BatchJob]]:
    """把可批任务按到达顺序切批；交互请求单独返回，不进批队列。"""
    validate_batch_config(config)
    batchable: list[BatchJob] = []
    interactive: list[BatchJob] = []
    for job in jobs:
        if job.mode == "interactive":
            interactive.append(job)
        elif job.mode == "batch":
            batchable.append(job)
        else:
            raise BatchError(f"未知 mode：{job.mode!r}（只允许 batch / interactive）")
    batches = [
        batchable[index : index + config.max_batch_size]
        for index in range(0, len(batchable), config.max_batch_size)
    ]
    return batches, interactive


def _run_one(
    job: BatchJob, config: BatchConfig, latency_ms: int, *, cache_hit: bool = False
) -> JobResult:
    if cache_hit:
        return JobResult(
            job_id=job.job_id,
            ok=True,
            text="（构造缓存命中）",
            usage_tokens=0,
            latency_ms=2,
            attempts=0,
        )
    attempts = 0
    last_error = ""
    for _ in range(config.max_retries + 1):
        attempts += 1
        if job.fail:
            last_error = f"construct:{job.job_id}:job_error"
            continue
        text = f"（构造批处理回复）{job.task}:{job.prompt[:20]}"
        usage = min(64, 8 + len(job.prompt))
        return JobResult(
            job_id=job.job_id,
            ok=True,
            text=text,
            usage_tokens=usage,
            latency_ms=latency_ms,
            attempts=attempts,
        )
    return JobResult(
        job_id=job.job_id,
        ok=False,
        text="",
        usage_tokens=0,
        latency_ms=latency_ms,
        attempts=attempts,
        error=last_error,
    )


def run_batch(
    batch: list[BatchJob],
    config: BatchConfig,
    *,
    latency_ms: int = 200,
    cache_hit_ids: set[str] | None = None,
) -> BatchResult:
    """执行一批任务：单项失败隔离，有限重试，汇总用量与延迟。"""
    validate_batch_config(config)
    hits = cache_hit_ids or set()
    results = tuple(
        _run_one(job, config, latency_ms, cache_hit=job.job_id in hits) for job in batch
    )
    ok_count = sum(1 for item in results if item.ok)
    fail_count = len(results) - ok_count
    usage = sum(item.usage_tokens for item in results)
    processing = max((item.latency_ms for item in results), default=0)
    return BatchResult(
        batch_index=0,
        results=results,
        ok_count=ok_count,
        fail_count=fail_count,
        usage_tokens=usage,
        processing_ms=processing,
        wait_ms=config.max_wait_ms if batch else 0,
    )
