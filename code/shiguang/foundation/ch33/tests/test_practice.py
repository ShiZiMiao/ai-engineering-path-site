"""练习测试：默认逐条 skip；填完一个 TODO，去掉对应 skip。"""

from __future__ import annotations

import numpy as np
import pytest

from practice import fpr, selection_rate, tpr

Y_TRUE = np.array([1, 1, 0, 0, 0])
Y_PRED = np.array([1, 0, 1, 0, 0])


@pytest.mark.skip(reason="TODO 1")
def test_selection_rate() -> None:
    assert selection_rate(Y_PRED) == pytest.approx(0.4)


@pytest.mark.skip(reason="TODO 2")
def test_tpr() -> None:
    assert tpr(Y_TRUE, Y_PRED) == pytest.approx(0.5)


@pytest.mark.skip(reason="TODO 3")
def test_fpr() -> None:
    assert fpr(Y_TRUE, Y_PRED) == pytest.approx(1 / 3)
