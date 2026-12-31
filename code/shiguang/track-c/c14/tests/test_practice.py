"""C14 练习断言：practice.py 未实现时自动 skip（不是环境问题）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import practice  # noqa: E402


def test_practice_locator_ok():
    try:
        assert practice.locator_ok("eval_protocol.md#frozen") is True
        assert practice.locator_ok("a.md#x; b.json#y") is True
        assert practice.locator_ok("a.md#x, b.json#y") is True
        assert practice.locator_ok("eval_protocol.md") is False
        assert practice.locator_ok("") is False
        assert practice.locator_ok("a.md#") is False
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_ready_item_passes():
    try:
        assert practice.ready_item_passes("done", "a.md#x", "") is True
        assert practice.ready_item_passes("done", "", "") is False
        assert practice.ready_item_passes("pending", "a.md#x", "") is False
        assert practice.ready_item_passes("na", "", "构造示例：不适用") is False
        with pytest.raises(ValueError):
            practice.ready_item_passes("unknown", "a.md#x", "")
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_due_within_window():
    try:
        assert practice.due_within_window("2026-12-20", "2026-12-20", 14) is True
        assert practice.due_within_window("2026-12-20", "2027-01-03", 14) is True
        assert practice.due_within_window("2026-12-20", "2027-01-04", 14) is False
        assert practice.due_within_window("2026-12-20", "2026-12-19", 14) is False
        with pytest.raises(ValueError):
            practice.due_within_window("2026/12/20", "2026-12-21", 14)
        with pytest.raises(ValueError):
            practice.due_within_window("2026-12-20", "2026-12-21", 0)
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_combine_status():
    try:
        assert practice.combine_status(["ok", "ok"]) == "ok"
        assert practice.combine_status(["ok", "ok_with_skip"]) == "ok_with_skip"
        assert practice.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
        with pytest.raises(ValueError):
            practice.combine_status([])
        with pytest.raises(ValueError):
            practice.combine_status(["done"])
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_overclaim_hits():
    try:
        assert practice.overclaim_hits("构造示例：全面领先", ["已上线", "全面领先"]) == ["全面领先"]
        assert practice.overclaim_hits("构造示例：只有构造读数", ["已上线"]) == []
        assert practice.overclaim_hits("构造示例", []) == []
        with pytest.raises(ValueError):
            practice.overclaim_hits(None, ["已上线"])  # type: ignore[arg-type]
    except NotImplementedError as exc:
        pytest.skip(str(exc))
