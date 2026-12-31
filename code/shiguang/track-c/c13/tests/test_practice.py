"""C13 练习断言：practice.py 未实现时自动 skip（不是环境问题）。"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import practice  # noqa: E402


def test_practice_kd_loss_value():
    try:
        val = practice.kd_loss([2.0, 0.0], [2.0, 0.0], 0, 1.0, 0.5)
    except NotImplementedError as exc:
        pytest.skip(str(exc))
    # 硬标签项：CE(softmax([2,0]), label 0) = −ln(e^2/(e^2+1))；软目标项为 0（学生与教师分布相同），乘 0.5
    p0 = math.exp(2.0) / (math.exp(2.0) + 1.0)
    expected = 0.5 * (-math.log(p0))
    assert abs(val - expected) < 1e-9


def test_practice_remaining_params():
    try:
        assert practice.remaining_params("unstructured", 8, 6, 0.5) == 24
        assert practice.remaining_params("structured", 8, 6, 0.5) == 24
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_practice_ties_trim_mask():
    try:
        out = practice.ties_trim_mask([[1.0, -5.0, 0.2, 3.0], [4.0, 2.0, -1.0, 0.0]], 0.5)
    except NotImplementedError as exc:
        pytest.skip(str(exc))
    assert len(out) == 2 and len(out[0]) == 4
    assert sum(1 for v in out[0] if v != 0.0) == 2


def test_practice_claim_status():
    try:
        assert practice.claim_status(0.82, [0.82], 0.0, "bitwise", 1) == "reproduced"
        assert practice.claim_status(0.82, [0.81, 0.83], 0.03, "statistical", 3) == "statistical_only"
        assert practice.claim_status(0.82, [0.60, 0.61], 0.02, "statistical", 3) == "not_reproduced"
        assert practice.claim_status(0.82, [0.85, 0.86], 0.02, "trend", 3, trend="higher") == "trend_only"
        assert practice.claim_status(0.82, [0.81, 0.83], 0.03, "statistical", 3, trend="same") == "statistical_only"
        assert practice.claim_status(0.82, [0.82], 0.0, "paper_only", 1) == "paper_only_unverified"
    except NotImplementedError as exc:
        pytest.skip(str(exc))
