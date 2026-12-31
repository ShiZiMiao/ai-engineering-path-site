"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import pytest

import practice


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_upload_violations_assertions():
    policy = {
        "allowed_types": ["image/png", "image/jpeg"],
        "max_bytes": 1000,
        "max_objects_per_seller": 5,
        "retention_days": 30,
        "require_magic_match": True,
        "forbid_metadata": True,
        "require_clean_scan": True,
    }
    good = {
        "content_type": "image/png",
        "size_bytes": 500,
        "magic_type": "image/png",
        "filename": "PA0001.png",
        "has_metadata": False,
        "scan_status": "clean",
        "seller_object_count": 1,
        "age_days": 2,
    }
    assert _skip_if_not_implemented(lambda: practice.upload_violations(good, policy)) == []
    bad = {
        "content_type": "image/gif",
        "size_bytes": 5000,
        "magic_type": "image/png",
        "filename": "../x.png",
        "has_metadata": True,
        "scan_status": "pending",
        "seller_object_count": 5,
        "age_days": 31,
    }
    assert practice.upload_violations(bad, policy) == [
        "content_type_not_allowed",
        "size_exceeded",
        "magic_mismatch",
        "bad_filename",
        "metadata_residual",
        "scan_pending",
        "quota_exceeded",
        "retention_expired",
    ]
    infected = {**good, "scan_status": "infected"}
    assert practice.upload_violations(infected, policy) == ["scan_infected"]
    relaxed = {**policy, "require_magic_match": False, "forbid_metadata": False, "require_clean_scan": False}
    assert practice.upload_violations({**bad, "content_type": "image/png"}, relaxed) == [
        "size_exceeded",
        "bad_filename",
        "quota_exceeded",
        "retention_expired",
    ]


def test_publish_decision_assertions():
    clean = {"draft_id": "DA0001", "risk_flags": []}
    risky = {"draft_id": "DA0002", "risk_flags": ["price_outlier"]}
    seller = {"id": "seller-sp001", "role": "seller"}
    reviewer = {"id": "reviewer-01", "role": "reviewer"}
    assert _skip_if_not_implemented(lambda: practice.publish_decision(clean, seller, None)) == ("allowed", [])
    assert practice.publish_decision(risky, seller, None) == ("needs_review", ["risk_flag_requires_review"])
    ok_approval = {
        "decision": "approve",
        "reviewer": "reviewer-01",
        "reviewer_role": "reviewer",
        "reason": "人工核对通过",
        "submitted_by": "seller-sp001",
    }
    assert practice.publish_decision(risky, reviewer, ok_approval) == ("allowed", [])
    self_approval = {**ok_approval, "reviewer": "seller-sp001", "submitted_by": "seller-sp001"}
    assert practice.publish_decision(risky, {"id": "seller-sp001", "role": "reviewer"}, self_approval) == (
        "denied",
        ["separation_of_duties_violation"],
    )
    bad_approval = {
        "decision": "reject",
        "reviewer": "operator-01",
        "reviewer_role": "operator",
        "reason": "",
        "submitted_by": "seller-sp001",
    }
    assert practice.publish_decision(risky, {"id": "", "role": "reviewer"}, bad_approval) == (
        "denied",
        ["approval_not_approved", "approver_not_reviewer", "missing_approval_reason", "missing_actor"],
    )
    # 审批记录缺 reviewer_role 时，actor 必须是 reviewer 才放行
    no_role = {"decision": "approve", "reviewer": "reviewer-01", "reason": "通过", "submitted_by": "seller-sp001"}
    assert practice.publish_decision(risky, {"id": "operator-01", "role": "operator"}, no_role) == (
        "denied",
        ["approver_not_reviewer"],
    )
    assert practice.publish_decision(risky, reviewer, no_role) == ("allowed", [])


def test_verify_audit_chain_assertions():
    import hashlib

    def make(seq: int, prev: str, action: str) -> dict:
        body = {"seq": seq, "prev_hash": prev, "action": action}
        body["hash"] = hashlib.sha256(
            __import__("json").dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return body

    genesis = "0" * 64
    first = make(1, genesis, "upload")
    second = make(2, first["hash"], "apply_release")
    chain = [first, second]
    assert _skip_if_not_implemented(lambda: practice.verify_audit_chain(chain)) == (True, None)
    assert practice.verify_audit_chain([]) == (True, None)
    tampered = [{**first}, {**second, "action": "改写"}]
    assert practice.verify_audit_chain(tampered) == (False, 2)
    assert practice.verify_audit_chain([first, {**second, "seq": 3}]) == (False, 2)
    assert practice.verify_audit_chain([{**first, "prev_hash": "1" * 64}]) == (False, 1)
    extra = [{**first, "injected": "x"}, second]
    assert practice.verify_audit_chain(extra) == (False, 1)


def test_release_blockers_assertions():
    good = {
        "version_pointers": {
            "assistant_version": "a17-v0.2",
            "prompt_version": "prompt-v0.2",
            "rule_version": "rules-v0.2",
            "data_version": "drafts-v1",
            "eval_set_version": "eval-v1",
            "compliance_record_version": "comp-v1",
            "previous_version": "a17-v0.1",
        },
        "expected_pointers": {"eval_set_version": "eval-v1"},
        "regression_gate_status": "pass",
        "compliance_recommendation": "all_ok_requires_human_gate",
        "approval": {"release_owner": "owner-01", "reviewer": "reviewer-02"},
        "rollback_plan": {
            "previous_version": "a17-v0.1",
            "trigger": "guardrail_breached",
            "owner": "operator-01",
            "steps": ["disable_feature_flag"],
        },
    }
    assert _skip_if_not_implemented(lambda: practice.release_blockers(good)) == []
    cases = {
        "missing_version_pointers": {**good, "version_pointers": {**good["version_pointers"], "prompt_version": ""}},
        "version_pointer_mismatch": {**good, "expected_pointers": {"eval_set_version": "eval-v2"}},
        "regression_gate_not_pass": {**good, "regression_gate_status": "skip"},
        "compliance_not_ready": {**good, "compliance_recommendation": "pending_confirmation"},
        "missing_approval": {**good, "approval": {"release_owner": "owner-01", "reviewer": ""}},
        "same_approver": {**good, "approval": {"release_owner": "owner-01", "reviewer": "owner-01"}},
        "missing_rollback_plan": {
            **good,
            "rollback_plan": {"previous_version": "a17-v0.1", "trigger": "", "owner": "", "steps": []},
        },
    }
    for expected, manifest in cases.items():
        assert expected in practice.release_blockers(manifest), expected
    without_prev_pointer = {
        **good,
        "version_pointers": {k: v for k, v in good["version_pointers"].items() if k != "previous_version"},
    }
    assert practice.release_blockers(without_prev_pointer) == ["missing_version_pointers"]
    everything = {
        "version_pointers": {},
        "expected_pointers": {"eval_set_version": "eval-v2"},
        "regression_gate_status": "blocked",
        "compliance_recommendation": "blocked",
        "approval": {"release_owner": "", "reviewer": ""},
        "rollback_plan": {},
    }
    assert practice.release_blockers(everything) == [
        "missing_version_pointers",
        "version_pointer_mismatch",
        "regression_gate_not_pass",
        "compliance_not_ready",
        "missing_approval",
        "missing_rollback_plan",
    ]
