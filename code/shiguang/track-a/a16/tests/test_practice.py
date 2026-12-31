"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_launch_recommendation_assertions():
    ok = {
        "license": "ok",
        "label": "ok",
        "safety": "ok",
        "risk": "ok",
        "incident": "ok",
        "review": "ok",
    }
    stages = ["license", "label", "safety", "risk", "incident", "review"]
    assert _skip_if_not_implemented(lambda: practice.launch_recommendation(ok)) == "all_ok_requires_human_gate"
    assert practice.launch_recommendation([ok[s] for s in stages]) == "all_ok_requires_human_gate"
    assert practice.launch_recommendation({**ok, "review": "ok_with_skip"}) == "pending_confirmation"
    assert practice.launch_recommendation({**ok, "label": "skip"}) == "pending_confirmation"
    assert practice.launch_recommendation({**ok, "risk": "fail"}) == "blocked"
    assert practice.launch_recommendation({**ok, "risk": "fail", "review": "ok_with_skip"}) == "blocked"
    assert practice.launch_recommendation({**ok, "license": "error"}) == "error"
    assert practice.launch_recommendation({**ok, "license": "weird"}) == "error"
    assert practice.launch_recommendation({}) == "error"
    assert practice.launch_recommendation([]) == "error"


def test_label_missing_fields_assertions():
    policy = {
        "requires_visible": True,
        "requires_metadata": True,
        "requires_disclosure": True,
        "requires_record": True,
    }
    good = {
        "source_type": "ai_generated",
        "visible_label": {"present": True, "text": "本内容由 AI 生成"},
        "metadata": {"ai_generated": True, "content_id": "CX-c-1", "source_type": "ai_generated"},
        "disclosure": {"present": True, "text": "页面说明"},
        "record": {"content_ref": "CX-c-1"},
    }
    assert _skip_if_not_implemented(lambda: practice.label_missing_fields(good, policy)) == []
    human = {"source_type": "human", "visible_label": {"present": False, "text": ""}}
    assert practice.label_missing_fields(human, policy) == []
    missing = {
        "source_type": "ai_generated",
        "visible_label": {"present": False, "text": ""},
        "metadata": {"ai_generated": True, "content_id": "CX-c-9", "source_type": "ai_generated"},
        "disclosure": {"present": False, "text": ""},
        "record": {},
    }
    assert practice.label_missing_fields(missing, policy) == ["visible_label", "disclosure", "record"]
    relaxed = {**policy, "requires_visible": False, "requires_disclosure": False, "requires_record": False}
    assert practice.label_missing_fields(missing, relaxed) == []
    with pytest.raises(ValueError):
        practice.label_missing_fields({"visible_label": {"present": True, "text": "x"}}, policy)
    with pytest.raises(ValueError):
        practice.label_missing_fields(good, {"requires_visible": True})


def test_risk_levels_assertions():
    scoring = {"high_threshold": 15, "residual_high_threshold": 10}
    item = {"likelihood": 4, "impact": 4, "residual_likelihood": 2, "residual_impact": 3}
    assert _skip_if_not_implemented(lambda: practice.risk_levels(item, scoring)) == (16, 6, True, False)
    low = {"likelihood": 2, "impact": 3, "residual_likelihood": 1, "residual_impact": 2}
    assert practice.risk_levels(low, scoring) == (6, 2, False, False)
    high_residual = {"likelihood": 1, "impact": 1, "residual_likelihood": 4, "residual_impact": 4}
    assert practice.risk_levels(high_residual, scoring) == (1, 16, False, True)
    with pytest.raises(ValueError):
        practice.risk_levels({"likelihood": 4, "impact": 4}, scoring)
    with pytest.raises(ValueError):
        practice.risk_levels({**item, "likelihood": 4.5}, scoring)
    with pytest.raises(ValueError):
        practice.risk_levels(item, {"high_threshold": 15})


def test_user_data_gaps_assertions():
    full = {
        "collection_scope": "仅字段与脱敏摘要",
        "retention": "90 天",
        "access_control": "按角色最小权限",
        "deidentification": "脱敏摘要",
        "authorization": "样本授权记录",
    }
    assert _skip_if_not_implemented(lambda: practice.user_data_gaps(full)) == []
    assert practice.user_data_gaps({}) == [
        "collection_scope",
        "retention",
        "access_control",
        "deidentification",
        "authorization",
    ]
    partial = {key: value for key, value in full.items() if key != "retention"}
    partial["authorization"] = ""
    assert practice.user_data_gaps(partial) == ["retention", "authorization"]
