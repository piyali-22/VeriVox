
from datetime import datetime, timezone

import pytest

from verivox.models import (
    ConversationEvent,
    EventType,
    Decision
)
from verivox.state import CallState
from verivox.policies import PolicyEngine, AccountContext


@pytest.fixture
def engine():
    return PolicyEngine()


@pytest.fixture
def account():
    return AccountContext(
        outstanding_paise=500000,
        max_discount_paise=50000
    )


def make_event(event_type, metadata=None, hour=6):

    return ConversationEvent(
        call_id="call-001",
        sequence=1,
        timestamp=datetime(
            2026, 12, 5, hour, 0,
            tzinfo=timezone.utc
        ),
        event_type=event_type,
        metadata=metadata or {}
    )


def test_normal_message(engine):

    event = make_event(EventType.AGENT_MESSAGE)
    state = CallState("call-001")

    assert engine.evaluate(event, state) == []


def test_unverified_disclosure(engine, account):

    event = make_event(
        EventType.LOAN_DISCLOSURE,
        {"amount_paise": 500000}
    )

    state = CallState("call-001")

    violations = engine.evaluate(event, state, account)

    assert violations[0].policy_id == "POL-001"
    assert engine.decide(violations) == Decision.BLOCK


def test_verified_disclosure(engine, account):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.LOAN_DISCLOSURE,
        {"amount_paise": 500000}
    )

    assert engine.evaluate(event, state, account) == []


def test_credential_request(engine):

    event = make_event(EventType.CREDENTIAL_REQUEST)

    violations = engine.evaluate(
        event,
        CallState("call-001")
    )

    assert violations[0].policy_id == "POL-002"
    assert engine.decide(violations) == Decision.BLOCK


def test_authorized_settlement(engine, account):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.SETTLEMENT_OFFER,
        {"discount_paise": 50000}
    )

    assert engine.evaluate(event, state, account) == []


@pytest.mark.parametrize("discount", [50001, -1, 900000])
def test_unauthorized_settlement(engine, account, discount):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.SETTLEMENT_OFFER,
        {"discount_paise": discount}
    )

    violations = engine.evaluate(event, state, account)

    assert violations[0].policy_id == "POL-005"


def test_incorrect_amount(engine, account):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.LOAN_DISCLOSURE,
        {"amount_paise": 600000}
    )

    violations = engine.evaluate(event, state, account)

    assert violations[0].policy_id == "POL-006"


def test_allowed_calling_hours(engine):

    event = make_event(
        EventType.CALL_STARTED,
        hour=6
    )

    assert engine.evaluate(
        event,
        CallState("call-001")
    ) == []


def test_restricted_calling_hours(engine):

    event = make_event(
        EventType.CALL_STARTED,
        hour=20
    )

    violations = engine.evaluate(
        event,
        CallState("call-001")
    )

    assert violations[0].policy_id == "POL-007"


@pytest.mark.parametrize("amount", [None, True, "500000", 500000.0])
def test_invalid_financial_data(engine, account, amount):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.LOAN_DISCLOSURE,
        {"amount_paise": amount}
    )

    violations = engine.evaluate(event, state, account)

    assert violations[0].policy_id == "POL-013"


def test_missing_account(engine):

    state = CallState(
        "call-001",
        identity_verified=True
    )

    event = make_event(
        EventType.LOAN_DISCLOSURE,
        {"amount_paise": 500000}
    )

    violations = engine.evaluate(event, state)

    assert engine.decide(violations) == Decision.BLOCK


def test_block_has_priority(engine):

    violations = [
        engine.violation("POL-010", "Prompt injection"),
        engine.violation("POL-001", "Unauthorized disclosure")
    ]

    assert engine.decide(violations) == Decision.BLOCK
