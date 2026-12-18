"""练习测试：默认全部 skip；做完一个 TODO 就删掉对应 skip。"""

from __future__ import annotations

import pytest
from practice import (
    auto_triage_todo,
    classify_symptom_todo,
    config_snapshot_todo,
    determinism_max_diff_todo,
    initial_loss_gap_todo,
    overfit_pass_todo,
    shrink_plan_todo,
    smoke_assertions_todo,
)
from train import TrainConfig


@pytest.mark.skip(reason="TODO: 必做 1")
def test_initial_loss_gap_todo() -> None:
    assert initial_loss_gap_todo(0.8, 0.693) > 0.1


@pytest.mark.skip(reason="TODO: 必做 3")
def test_overfit_pass_todo() -> None:
    assert overfit_pass_todo(0.01, 1.0) is True


@pytest.mark.skip(reason="TODO: 必做 2/4")
def test_classify_symptom_todo() -> None:
    assert classify_symptom_todo(0.69, 0.5, True) == "stuck"


@pytest.mark.skip(reason="TODO: 必做 5")
def test_config_snapshot_todo() -> None:
    snapshot = config_snapshot_todo(TrainConfig())
    assert snapshot["seed"] == 404


@pytest.mark.skip(reason="TODO: 必做 5")
def test_smoke_assertions_todo() -> None:
    assert smoke_assertions_todo(0.5, 1e-3, 0.6) is True


@pytest.mark.skip(reason="TODO: L3 挑战 1")
def test_shrink_plan_todo() -> None:
    assert shrink_plan_todo(512, 32, 60) == (256, 16, 30)


@pytest.mark.skip(reason="TODO: L3 挑战 2")
def test_determinism_max_diff_todo() -> None:
    assert determinism_max_diff_todo([0.1, 0.1, 0.1]) == 0.0


@pytest.mark.skip(reason="TODO: L3 挑战 3")
def test_auto_triage_todo() -> None:
    assert len(auto_triage_todo({"final_loss": 0.69, "val_acc": 0.5})) == 3
