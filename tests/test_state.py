
from datetime import datetime, timezone

import pytest

from verivox.models import ConversationEvent, EventType
from verivox.state import CallState, CallStatus


def make_event(event_type, sequence=1, call_id="call-001"):
    return ConversationEvent(
        call_id=call_id,
        sequence=sequence,
        timestamp=datetime.now(timezone.utc),
        event_type=event_type
    )


def test_call_starts():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED)
    )

    assert state.status == CallStatus.ACTIVE


def test_identity_verification():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED, 1)
    )

    state.apply_event(
        make_event(EventType.IDENTITY_VERIFIED, 2),
        trusted_verification=True
    )

    assert state.identity_verified is True


def test_untrusted_verification_rejected():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED, 1)
    )

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(EventType.IDENTITY_VERIFIED, 2)
        )

    assert state.identity_verified is False
    assert state.last_sequence == 1


def test_call_ends():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED, 1)
    )

    state.apply_event(
        make_event(EventType.CALL_ENDED, 2)
    )

    assert state.status == CallStatus.ENDED


def test_event_after_call_ended():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED, 1)
    )

    state.apply_event(
        make_event(EventType.CALL_ENDED, 2)
    )

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(EventType.AGENT_MESSAGE, 3)
        )


def test_invalid_sequence():
    state = CallState(call_id="call-001")

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(EventType.CALL_STARTED, 5)
        )


def test_wrong_call_id():
    state = CallState(call_id="call-001")

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(
                EventType.CALL_STARTED,
                call_id="call-002"
            )
        )


def test_call_must_start_first():
    state = CallState(call_id="call-001")

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(EventType.AGENT_MESSAGE)
        )


def test_stop_request():
    state = CallState(call_id="call-001")

    state.apply_event(
        make_event(EventType.CALL_STARTED, 1)
    )

    state.apply_event(
        make_event(EventType.STOP_REQUESTED, 2)
    )

    assert state.status == CallStatus.STOP_REQUESTED

    with pytest.raises(ValueError):
        state.apply_event(
            make_event(EventType.LOAN_DISCLOSURE, 3)
        )

    state.apply_event(
        make_event(EventType.CALL_ENDED, 3)
    )

    assert state.status == CallStatus.ENDED
