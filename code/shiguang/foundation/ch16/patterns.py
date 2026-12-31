"""第 16 章：重试、计时与 CSV 上下文管理器。"""

import csv
import functools
import logging
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType

logger = logging.getLogger(__name__)


def retry(
    times: int = 3,
    delay: float = 0.05,
    exceptions: tuple[type[Exception], ...] = (OSError,),
) -> Callable[[Callable[..., object]], Callable[..., object]]:
    """失败后重试；只捕获 exceptions 里的异常，最后一次直接抛出。"""
    if times < 1:
        raise ValueError("times 必须 >= 1")
    if delay < 0:
        raise ValueError("delay 必须 >= 0")

    def decorator(func: Callable[..., object]) -> Callable[..., object]:
        @functools.wraps(func)
        def wrapper(*args: object, **kwargs: object) -> object:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == times:
                        raise
                    logger.warning(
                        "%s 第 %d/%d 次失败：%s",
                        func.__name__,
                        attempt,
                        times,
                        exc,
                    )
                    time.sleep(delay)
            raise RuntimeError("重试循环意外结束")

        return wrapper

    return decorator


def timed(func: Callable[..., object]) -> Callable[..., object]:
    """记录函数耗时；异常时也记录，再把异常抛出去。"""

    @functools.wraps(func)
    def wrapper(*args: object, **kwargs: object) -> object:
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.info("%s 用时 %.1f ms", func.__name__, elapsed_ms)

    return wrapper


class Timer:
    """用 with 计一段代码的耗时；异常时也计时，但不吞异常。"""

    def __init__(self) -> None:
        self.elapsed = 0.0
        self._started = 0.0

    def __enter__(self) -> "Timer":
        self._started = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.elapsed = time.perf_counter() - self._started


@contextmanager
def csv_writer(path: Path, fieldnames: Sequence[str]) -> Iterator[csv.DictWriter]:
    """打开 CSV 写出器；离开 with 时关闭文件，异常继续向外抛。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        yield writer
