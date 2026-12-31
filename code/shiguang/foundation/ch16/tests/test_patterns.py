"""第 16 章：生成器、装饰器与上下文管理器测试。"""

import logging
from pathlib import Path

import pytest

from patterns import Timer, csv_writer, retry, timed
from report import FIELDS, iter_rows

HEADER = "item_id,title,price,condition,category\n"


def write_csv(path: Path) -> None:
    path.write_text(
        HEADER + "SP001,机械键盘,300元,九成新,数码\n" + "SP002,家用厨具,80元,九成新,生活用品\n",
        encoding="utf-8",
    )


def test_iter_rows_is_lazy_and_single_use(tmp_path: Path) -> None:
    path = tmp_path / "products.csv"
    write_csv(path)
    gen = iter_rows(path)
    assert next(gen)["item_id"] == "SP001"
    assert [row["item_id"] for row in gen] == ["SP002"]
    with pytest.raises(StopIteration):
        next(gen)


def test_iter_rows_close_releases_file(tmp_path: Path) -> None:
    path = tmp_path / "products.csv"
    write_csv(path)
    gen = iter_rows(path)
    assert next(gen)["item_id"] == "SP001"
    gen.close()
    path.unlink()
    assert not path.exists()


def test_retry_succeeds_after_two_failures() -> None:
    calls: list[int] = []

    def flaky() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise OSError("busy")
        return "ok"

    wrapped = retry(times=3, delay=0)(flaky)
    assert wrapped() == "ok"
    assert len(calls) == 3
    assert wrapped.__name__ == "flaky"


def test_retry_raises_last_error() -> None:
    calls: list[int] = []

    def broken() -> None:
        calls.append(1)
        raise OSError("still busy")

    wrapped = retry(times=2, delay=0)(broken)
    with pytest.raises(OSError, match="still busy"):
        wrapped()
    assert len(calls) == 2


def test_retry_does_not_catch_other_errors() -> None:
    calls: list[int] = []

    def bad_value() -> None:
        calls.append(1)
        raise ValueError("参数错误")

    wrapped = retry(times=3, delay=0)(bad_value)
    with pytest.raises(ValueError, match="参数错误"):
        wrapped()
    assert len(calls) == 1


def test_retry_rejects_zero_times() -> None:
    with pytest.raises(ValueError, match="times"):
        retry(times=0)


def test_timed_returns_value_and_preserves_name(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    @timed
    def add(a: int, b: int) -> int:
        return a + b

    assert add(1, 2) == 3
    assert add.__name__ == "add"
    assert "add 用时" in caplog.text


def test_timed_logs_on_exception(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    @timed
    def boom() -> None:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        boom()
    assert "boom 用时" in caplog.text


def test_csv_writer_writes_header_and_rows(tmp_path: Path) -> None:
    path = tmp_path / "out" / "export.csv"
    with csv_writer(path, FIELDS) as writer:
        writer.writerow(
            {
                "item_id": "SP001",
                "title": "机械键盘",
                "price": "300元",
                "condition": "九成新",
                "category": "数码",
            }
        )
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == ",".join(FIELDS)
    assert len(lines) == 2
    assert "SP001" in lines[1]


def test_csv_writer_closes_and_propagates_on_error(tmp_path: Path) -> None:
    path = tmp_path / "export.csv"
    with pytest.raises(RuntimeError, match="boom"):
        with csv_writer(path, FIELDS) as writer:
            writer.writerow(
                {
                    "item_id": "SP001",
                    "title": "机械键盘",
                    "price": "300元",
                    "condition": "九成新",
                    "category": "数码",
                }
            )
            raise RuntimeError("boom")
    assert path.read_text(encoding="utf-8").startswith(",".join(FIELDS))
    path.unlink()
    assert not path.exists()


def test_timer_measures_block() -> None:
    with Timer() as timer:
        sum(range(1000))
    assert timer.elapsed >= 0


def test_timer_does_not_swallow_exception() -> None:
    timer = Timer()
    with pytest.raises(RuntimeError, match="boom"):
        with timer:
            raise RuntimeError("boom")
    assert timer.elapsed >= 0
