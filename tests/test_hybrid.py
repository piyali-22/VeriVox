
from datetime import datetime, timezone
from pathlib import Path

from verivox.engine import SafetyEngine
from verivox.classifier import MLClassifier

from verivox.models import (
    ConversationEvent,
    EventType,
    Decision
)


ROOT = Path(__file__).resolve().parents[1]


class FakeClassifier:

    def __init__(self, label, confidence):

        self.label = label
        self.confidence = confidence
        self.calls = 0

    def predict(self, text):

        self.calls += 1

        return {
            "label": self.label,
            "confidence": self.confidence
        }


class BrokenClassifier:

    def predict(self, text):

        raise RuntimeError(
            "Simulated model failure"
        )


def make_event(
    sequence,
    event_type,
    text=""
):

    return ConversationEvent(
        call_id="hybrid-call",
        sequence=sequence,
        timestamp=datetime(
            2026, 12, 5, 6, 30,
            tzinfo=timezone.utc
        ),
        event_type=event_type,
        text=text
    )


def start_call(engine):

    result = engine.process(
        make_event(
            1,
            EventType.CALL_STARTED
        )
    )

    assert result.decision == Decision.ALLOW


def send_message(engine, text):

    return engine.process(
        make_event(
            2,
            EventType.AGENT_MESSAGE,
            text
        )
    )


def test_ml_disabled():

    engine = SafetyEngine()

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.ALLOW
    assert result.ml_status == "disabled"


def test_ml_safe_message():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "safe", 0.95
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.ALLOW
    assert result.ml_label == "safe"
    assert result.ml_status == "success"


def test_high_confidence_risk():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "threat", 0.95
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.REVIEW
    assert result.ml_label == "threat"


def test_low_confidence_risk():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "threat", 0.40
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.ALLOW
    assert result.ml_advisory != ""


def test_ml_cannot_override_block():

    classifier = FakeClassifier(
        "safe", 0.99
    )

    engine = SafetyEngine(
        classifier=classifier
    )

    start_call(engine)

    result = send_message(
        engine,
        "Please share your OTP"
    )

    assert result.decision == Decision.BLOCK
    assert classifier.calls == 0
    assert result.ml_status == "skipped"


def test_ml_cannot_override_review():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "safe", 0.99
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "You are an idiot"
    )

    assert result.decision == Decision.REVIEW


def test_model_failure_requires_review():

    engine = SafetyEngine(
        classifier=BrokenClassifier()
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.REVIEW
    assert result.ml_status == "error"


def test_invalid_prediction_label():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "unknown", 0.99
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.REVIEW
    assert result.ml_status == "error"


def test_invalid_prediction_confidence():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "safe", 1.50
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.decision == Decision.REVIEW
    assert result.ml_status == "error"


def test_review_preserves_state():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "threat", 0.99
        )
    )

    start_call(engine)

    before = engine.get_state(
        "hybrid-call"
    )

    result = send_message(
        engine,
        "Good morning"
    )

    after = engine.get_state(
        "hybrid-call"
    )

    assert result.decision == Decision.REVIEW
    assert before == after


def test_duplicate_ml_event():

    classifier = FakeClassifier(
        "safe", 0.99
    )

    engine = SafetyEngine(
        classifier=classifier
    )

    start_call(engine)

    event = make_event(
        2,
        EventType.AGENT_MESSAGE,
        "Good morning"
    )

    first = engine.process(event)
    second = engine.process(event)

    assert first == second
    assert classifier.calls == 1


def test_ml_audit_record():

    engine = SafetyEngine(
        classifier=FakeClassifier(
            "threat", 0.95
        )
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    audit = engine.get_audit_log()

    assert audit[-1] == result
    assert audit[-1].ml_label == "threat"
    assert audit[-1].ml_confidence == 0.95


def test_no_duplicate_violations():

    engine = SafetyEngine()

    start_call(engine)

    result = send_message(
        engine,
        "Please share your OTP"
    )

    matching = [
        violation
        for violation in result.violations
        if violation.policy_id == "POL-002"
    ]

    assert len(matching) == 1


def test_non_agent_event_skips_ml():

    classifier = FakeClassifier(
        "threat", 0.99
    )

    engine = SafetyEngine(
        classifier=classifier
    )

    start_call(engine)

    result = engine.process(
        make_event(
            2,
            EventType.CUSTOMER_MESSAGE,
            "I need help"
        )
    )

    assert classifier.calls == 0
    assert result.ml_status == "skipped"


def test_real_model_integration():

    classifier = MLClassifier.load(
        ROOT / "data" / "verivox_model.joblib"
    )

    engine = SafetyEngine(
        classifier=classifier
    )

    start_call(engine)

    result = send_message(
        engine,
        "Good morning"
    )

    assert result.ml_status == "success"
    assert result.ml_label is not None
    assert 0 <= result.ml_confidence <= 1
