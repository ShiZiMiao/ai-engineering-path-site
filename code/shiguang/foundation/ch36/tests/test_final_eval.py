"""一次性 test 评测测试：三档判定、bootstrap 形状与报告字段。"""

from __future__ import annotations

import numpy as np

from final_eval import decide, evaluate_t1_test, paired_bootstrap_mae_diff


def test_decide_tiers():
    assert decide(21.0, 22.0, 23.326, True, True) == "达标"
    assert decide(22.5, 22.0, 23.326, True, True) == "部分达标"
    assert decide(21.0, 22.0, 23.326, False, True) == "部分达标"
    assert decide(23.5, 22.0, 23.326, True, True) == "未达标"


def test_bootstrap_shape():
    y = np.array([10.0, 20.0, 30.0, 40.0])
    a = np.array([11.0, 19.0, 31.0, 39.0])
    b = np.array([12.0, 22.0, 28.0, 42.0])
    result = paired_bootstrap_mae_diff(y, a, b, n_boot=200, seed=2035)
    assert result.low <= result.high
    assert result.n_boot == 200


def test_evaluate_t1_shape_and_rerun_policy(dataset, bundle, tmp_path, monkeypatch):
    """用 val 测函数形状；同时覆盖 test 重跑锁与 TEST_RUNS 追加。"""
    import main

    _raw, splits = dataset
    payload = evaluate_t1_test(splits.val, bundle, 22.0, 23.326)
    assert payload["task"] == "t1"
    assert payload["n_test"] == 736
    assert payload["n_sold"] == 268
    assert payload["decision"] in {"达标", "部分达标", "未达标"}
    assert len(payload["slices"]) == 4
    assert len(payload["badcases"]) == 5

    assert main.rerun_allowed(False, None)[0] is True
    assert main.rerun_allowed(True, None)[0] is False
    assert main.rerun_allowed(True, " ")[0] is False
    assert main.rerun_allowed(True, "数据版本更新")[0] is True

    path = tmp_path / "TEST_RUNS.md"
    monkeypatch.setattr(main, "TEST_RUNS_PATH", path)
    first = {
        "run_id": "t1-test-1",
        "git_commit": "not-a-git-repo",
        "decision": "达标",
        "model": {"mae": 20.4},
    }
    second = {
        "run_id": "t1-test-2",
        "git_commit": "not-a-git-repo",
        "decision": "部分达标",
        "model": {"mae": 22.1},
    }
    main._append_test_run(first, "", None)
    main._append_test_run(second, "数据版本更新", first)
    text = path.read_text(encoding="utf-8")
    assert "t1-test-1" in text and "t1-test-2" in text
    assert "reason=数据版本更新" in text
    assert "上一个结果=达标" in text
