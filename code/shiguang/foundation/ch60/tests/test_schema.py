from __future__ import annotations

import pytest

from schema import BusinessError, SchemaError, check_business, parse_inquiry


def test_parse_valid() -> None:
    inquiry = parse_inquiry(
        '{"item_id":"SP001","intent":"price","budget_yuan":260,"needs_human":true}'
    )
    assert inquiry.item_id == "SP001"
    assert inquiry.budget_yuan == 260


def test_invalid_json() -> None:
    with pytest.raises(SchemaError) as exc:
        parse_inquiry("好的，我来看看。")
    assert "不是合法 JSON" in str(exc.value)


def test_wrong_type() -> None:
    with pytest.raises(SchemaError) as exc:
        parse_inquiry(
            '{"item_id":"SP001","intent":"price","budget_yuan":"三百","needs_human":true}'
        )
    assert "budget_yuan" in str(exc.value)


def test_bad_enum() -> None:
    with pytest.raises(SchemaError) as exc:
        parse_inquiry(
            '{"item_id":"SP001","intent":"bargain","budget_yuan":null,"needs_human":true}'
        )
    assert "intent" in str(exc.value)


def test_missing_field() -> None:
    with pytest.raises(SchemaError) as exc:
        parse_inquiry('{"item_id":"SP001","intent":"price","budget_yuan":null}')
    assert "needs_human" in str(exc.value)


def test_negative_budget() -> None:
    with pytest.raises(SchemaError):
        parse_inquiry('{"item_id":"SP001","intent":"price","budget_yuan":-1,"needs_human":true}')


def test_business_error_for_unknown_item() -> None:
    inquiry = parse_inquiry(
        '{"item_id":"SP999","intent":"price","budget_yuan":null,"needs_human":true}'
    )
    with pytest.raises(BusinessError) as exc:
        check_business(inquiry)
    assert "SP999" in str(exc.value)
