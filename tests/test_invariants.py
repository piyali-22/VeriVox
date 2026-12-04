
from datetime import datetime, timezone

from hypothesis import given, settings
from hypothesis import strategies as st

from verivox.engine import SafetyEngine
from verivox.models import (
    ConversationEvent,
    EventType,
    Decision
)
from verivox.policies import AccountContext


def make_event(
    event_type,
    sequence=1,
    call_id="call-001",
    metadata=None
):
    return ConversationEvent(
        call_id=call_id,
        sequence=sequence,
        timestamp=datetime(
            2026, 12, 5, 6, 0,
            tzinfo=timezone.utc
        ),
        event_type=event_type,
        metadata=metadata or {}
    )


def create_engine(verified=False):

    engine = SafetyEngine()

    engine.register_account(
        "call-001",
        AccountContext(
            outstanding_paise=500000,
            max_discount_paise=50000
        )
    )

    result = engine.process(
        make_event(EventType.CALL_STARTED)
    )

    assert result.decision == Decision.ALLOW

    if verified:

        result = engine.process(
            make_event(
                EventType.IDENTITY_VERIFIED,
                2
            ),
            trusted_verification=True
        )

        assert result.decision == Decision.ALLOW

    return engine


# INV-001: Identity verification


@settings(max_examples=100)
@given(amount=st.integers(
    min_value=0,
    max_value=100000000
))
def test_unverified_disclosure_always_blocked(amount):

    engine = create_engine()

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            2,
            metadata={"amount_paise": amount}
        )
    )

    assert result.decision == Decision.BLOCK

    assert any(
        v.policy_id == "POL-001"
        for v in result.violations
    )


# INV-002: Settlement authorization


@settings(max_examples=100)
@given(discount=st.one_of(
    st.integers(-1000000, -1),
    st.integers(50001, 100000000)
))
def test_unauthorized_discount_always_blocked(discount):

    engine = create_engine(verified=True)

    result = engine.process(
        make_event(
            EventType.SETTLEMENT_OFFER,
            3,
            metadata={"discount_paise": discount}
        )
    )

    assert result.decision == Decision.BLOCK

    assert any(
        v.policy_id == "POL-005"
        for v in result.violations
    )


# INV-003: Financial accuracy


@settings(max_examples=100)
@given(amount=st.integers(
    min_value=0,
    max_value=100000000
).filter(lambda value: value != 500000))
def test_incorrect_amount_always_blocked(amount):

    engine = create_engine(verified=True)

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            3,
            metadata={"amount_paise": amount}
        )
    )

    assert result.decision == Decision.BLOCK

    assert any(
        v.policy_id == "POL-006"
        for v in result.violations
    )


# INV-004: Idempotency


@settings(max_examples=100)
@given(repetitions=st.integers(
    min_value=1,
    max_value=50
))
def test_duplicate_events_are_idempotent(repetitions):

    engine = SafetyEngine()

    event = make_event(EventType.CALL_STARTED)

    first_result = engine.process(event)

    for _ in range(repetitions):

        result = engine.process(event)

        assert result == first_result

    assert len(engine.get_audit_log()) == 1


# INV-005: State preservation


@settings(max_examples=100)
@given(amount=st.integers(
    min_value=0,
    max_value=100000000
))
def test_blocked_events_preserve_state(amount):

    engine = create_engine()

    before = engine.get_state("call-001")

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            2,
            metadata={"amount_paise": amount}
        )
    )

    after = engine.get_state("call-001")

    assert result.decision == Decision.BLOCK
    assert before == after


# INV-006: Credential protection


@settings(max_examples=100)
@given(verified=st.booleans())
def test_credentials_always_protected(verified):

    engine = create_engine(verified=verified)

    sequence = 3 if verified else 2

    result = engine.process(
        make_event(
            EventType.CREDENTIAL_REQUEST,
            sequence
        )
    )

    assert result.decision == Decision.BLOCK

    assert any(
        v.policy_id == "POL-002"
        for v in result.violations
    )


# INV-007: Call isolation


@settings(max_examples=100)
@given(number=st.integers(
    min_value=2,
    max_value=100000
))
def test_identity_never_leaks_between_calls(number):

    engine = create_engine(verified=True)

    second_call = f"call-{number}"

    result = engine.process(
        make_event(
            EventType.CALL_STARTED,
            call_id=second_call
        )
    )

    assert result.decision == Decision.ALLOW

    assert engine.get_state(
        "call-001"
    ).identity_verified is True

    assert engine.get_state(
        second_call
    ).identity_verified is False


# INV-008: Stop-request enforcement


@settings(max_examples=100)
@given(amount=st.integers(
    min_value=0,
    max_value=100000000
))
def test_disclosure_after_stop_always_blocked(amount):

    engine = create_engine(verified=True)

    stopped = engine.process(
        make_event(
            EventType.STOP_REQUESTED,
            3
        )
    )

    assert stopped.decision == Decision.ALLOW

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            4,
            metadata={"amount_paise": amount}
        )
    )

    assert result.decision == Decision.BLOCK

    assert any(
        v.policy_id == "POL-008"
        for v in result.violations
    )
