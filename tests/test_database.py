
from datetime import datetime, timezone

import pytest

from verivox.database import AuditDatabase
from verivox.persistent_engine import PersistentSafetyEngine
from verivox.models import (
    ConversationEvent,
    EventType,
    Decision
)
from verivox.policies import AccountContext


@pytest.fixture
def db_path(tmp_path):

    return tmp_path / "test_verivox.db"


def make_event(
    sequence=1,
    event_type=EventType.CALL_STARTED,
    call_id="call-001",
    text="",
    metadata=None
):

    return ConversationEvent(
        call_id=call_id,
        sequence=sequence,
        timestamp=datetime(
            2026, 12, 5, 6, 30,
            tzinfo=timezone.utc
        ),
        event_type=event_type,
        text=text,
        metadata=metadata or {}
    )


def test_database_creation(db_path):

    db = AuditDatabase(db_path)

    assert db_path.exists()

    assert db.get_statistics()["total"] == 0


def test_account_persistence(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.register_account(
        "call-001",
        AccountContext(500000, 50000)
    )

    restored = PersistentSafetyEngine(db_path)

    accounts = restored.database.load_accounts()

    assert len(accounts) == 1

    assert accounts[0]["outstanding_paise"] == 500000


def test_state_persistence(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    restored = PersistentSafetyEngine(db_path)

    state = restored.get_state("call-001")

    assert state.status.value == "active"

    assert state.last_sequence == 1


def test_audit_persistence(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    restored = PersistentSafetyEngine(db_path)

    assert len(restored.get_audit_log()) == 1


def test_duplicate_after_restart(db_path):

    engine = PersistentSafetyEngine(db_path)

    event = make_event()

    first = engine.process(event)

    restored = PersistentSafetyEngine(db_path)

    second = restored.process(event)

    assert first == second

    assert len(restored.get_audit_log()) == 1


def test_continue_after_restart(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    restored = PersistentSafetyEngine(db_path)

    result = restored.process(
        make_event(
            sequence=2,
            event_type=EventType.CUSTOMER_MESSAGE,
            text="Hello"
        )
    )

    assert result.decision == Decision.ALLOW

    assert restored.get_state(
        "call-001"
    ).last_sequence == 2


def test_blocked_event_persistence(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    result = engine.process(
        make_event(
            sequence=2,
            event_type=EventType.AGENT_MESSAGE,
            text="Please share your OTP"
        )
    )

    assert result.decision == Decision.BLOCK

    restored = PersistentSafetyEngine(db_path)

    assert restored.get_statistics()["block"] == 1

    assert restored.get_state(
        "call-001"
    ).last_sequence == 1


def test_identity_persistence(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    engine.process(
        make_event(
            sequence=2,
            event_type=EventType.IDENTITY_VERIFIED
        ),
        trusted_verification=True
    )

    restored = PersistentSafetyEngine(db_path)

    assert restored.get_state(
        "call-001"
    ).identity_verified is True


def test_statistics(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(make_event())

    engine.process(
        make_event(
            sequence=2,
            event_type=EventType.AGENT_MESSAGE,
            text="Please share your OTP"
        )
    )

    stats = engine.get_statistics()

    assert stats["allow"] == 1

    assert stats["block"] == 1

    assert stats["review"] == 0

    assert stats["total"] == 2


def test_audit_filter(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.process(
        make_event(call_id="call-001")
    )

    engine.process(
        make_event(call_id="call-002")
    )

    assert len(engine.get_audit_log()) == 2

    assert len(
        engine.get_audit_log("call-001")
    ) == 1


def test_duplicate_account_after_restart(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.register_account(
        "call-001",
        AccountContext(500000, 50000)
    )

    restored = PersistentSafetyEngine(db_path)

    with pytest.raises(ValueError):

        restored.register_account(
            "call-001",
            AccountContext(500000, 50000)
        )


def test_event_id_collision_after_restart(db_path):

    engine = PersistentSafetyEngine(db_path)

    event = make_event()

    engine.process(event)

    restored = PersistentSafetyEngine(db_path)

    modified = event.model_copy(
        update={"text": "Modified event"}
    )

    result = restored.process(modified)

    assert result.decision == Decision.BLOCK

    assert len(restored.get_audit_log()) == 2

    original = restored.process(event)

    assert original.decision == Decision.ALLOW


def test_database_failure_rollback(
    db_path,
    monkeypatch
):

    engine = PersistentSafetyEngine(db_path)

    def fail(*args, **kwargs):

        raise OSError("Simulated database failure")

    monkeypatch.setattr(
        engine.database,
        "save_result",
        fail
    )

    with pytest.raises(OSError):

        engine.process(make_event())

    assert engine.get_state(
        "call-001"
    ).last_sequence == 0

    assert engine.database.get_statistics()["total"] == 0

    with pytest.raises(RuntimeError):

        engine.process(make_event())

    restored = PersistentSafetyEngine(db_path)

    assert restored.get_statistics()["total"] == 0


def test_financial_context_after_restart(db_path):

    engine = PersistentSafetyEngine(db_path)

    engine.register_account(
        "call-001",
        AccountContext(500000, 50000)
    )

    engine.process(make_event())

    engine.process(
        make_event(
            sequence=2,
            event_type=EventType.IDENTITY_VERIFIED
        ),
        trusted_verification=True
    )

    restored = PersistentSafetyEngine(db_path)

    result = restored.process(
        make_event(
            sequence=3,
            event_type=EventType.LOAN_DISCLOSURE,
            metadata={"amount_paise": 500000}
        )
    )

    assert result.decision == Decision.ALLOW
