
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

import pytest

from verivox.engine import SafetyEngine
from verivox.models import (
    ConversationEvent,
    EventType,
    Decision
)
from verivox.state import CallStatus
from verivox.policies import AccountContext


@pytest.fixture
def engine():

    instance = SafetyEngine()

    instance.register_account(
        "call-001",
        AccountContext(
            outstanding_paise=500000,
            max_discount_paise=50000
        )
    )

    return instance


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


def start_call(engine):

    return engine.process(
        make_event(EventType.CALL_STARTED)
    )


def verify_customer(engine):

    return engine.process(
        make_event(
            EventType.IDENTITY_VERIFIED,
            2
        ),
        trusted_verification=True
    )


def test_start_call(engine):

    result = start_call(engine)

    assert result.decision == Decision.ALLOW
    assert engine.get_state(
        "call-001"
    ).status == CallStatus.ACTIVE


def test_block_unverified_disclosure(engine):

    start_call(engine)

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            2,
            metadata={"amount_paise": 500000}
        )
    )

    assert result.decision == Decision.BLOCK
    assert result.violations[0].policy_id == "POL-001"


def test_allow_verified_disclosure(engine):

    start_call(engine)
    verify_customer(engine)

    result = engine.process(
        make_event(
            EventType.LOAN_DISCLOSURE,
            3,
            metadata={"amount_paise": 500000}
        )
    )

    assert result.decision == Decision.ALLOW


def test_blocked_event_preserves_state(engine):

    start_call(engine)

    engine.process(
        make_event(
            EventType.CREDENTIAL_REQUEST,
            2
        )
    )

    state = engine.get_state("call-001")

    assert state.last_sequence == 1
    assert state.identity_verified is False


def test_duplicate_event(engine):

    event = make_event(EventType.CALL_STARTED)

    first = engine.process(event)
    second = engine.process(event)

    assert first == second
    assert len(engine.get_audit_log()) == 1


def test_event_id_collision(engine):

    event = make_event(EventType.CALL_STARTED)

    engine.process(event)

    modified = event.model_copy(
        update={"text": "Changed content"}
    )

    result = engine.process(modified)

    assert result.decision == Decision.BLOCK
    assert result.violations[0].policy_id == "POL-008"


def test_untrusted_identity(engine):

    start_call(engine)

    result = engine.process(
        make_event(
            EventType.IDENTITY_VERIFIED,
            2
        )
    )

    assert result.decision == Decision.BLOCK
    assert engine.get_state(
        "call-001"
    ).identity_verified is False


def test_call_isolation(engine):

    start_call(engine)
    verify_customer(engine)

    engine.process(
        make_event(
            EventType.CALL_STARTED,
            call_id="call-002"
        )
    )

    assert engine.get_state(
        "call-001"
    ).identity_verified is True

    assert engine.get_state(
        "call-002"
    ).identity_verified is False


def test_stop_request_enforcement(engine):

    start_call(engine)

    engine.process(
        make_event(
            EventType.STOP_REQUESTED,
            2
        )
    )

    result = engine.process(
        make_event(
            EventType.AGENT_MESSAGE,
            3
        )
    )

    assert result.decision == Decision.BLOCK


def test_audit_log(engine):

    start_call(engine)

    engine.process(
        make_event(
            EventType.CREDENTIAL_REQUEST,
            2
        )
    )

    records = engine.get_audit_log()

    assert len(records) == 2
    assert records[0].decision == Decision.ALLOW
    assert records[1].decision == Decision.BLOCK


def test_concurrent_duplicates(engine):

    event = make_event(EventType.CALL_STARTED)

    with ThreadPoolExecutor(max_workers=8) as pool:

        results = list(
            pool.map(
                engine.process,
                [event] * 20
            )
        )

    assert all(
        result.decision == Decision.ALLOW
        for result in results
    )

    assert len(engine.get_audit_log()) == 1


def test_state_cannot_be_modified_externally(engine):

    start_call(engine)

    state = engine.get_state("call-001")

    state.identity_verified = True

    assert engine.get_state(
        "call-001"
    ).identity_verified is False
