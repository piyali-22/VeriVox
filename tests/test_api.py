
from datetime import datetime, timezone

import pytest

from fastapi.testclient import TestClient

from verivox.api import create_app


class SafeClassifier:

    def predict(self, text):

        return {
            "label": "safe",
            "confidence": 0.95
        }


@pytest.fixture
def client(tmp_path):

    app = create_app(
        database_path=tmp_path / "api_test.db",
        classifier=SafeClassifier(),
        verification_key="test-verification-key"
    )

    with TestClient(app) as test_client:

        yield test_client


def event(
    sequence=1,
    event_type="call_started",
    call_id="test-call",
    text="",
    metadata=None
):

    return {
        "event_id": f"{call_id}-{sequence}-{event_type}",
        "call_id": call_id,
        "sequence": sequence,
        "timestamp": datetime(
            2026, 12, 5, 6, 30,
            tzinfo=timezone.utc
        ).isoformat(),
        "event_type": event_type,
        "text": text,
        "metadata": metadata or {}
    }


def start_call(client):

    response = client.post(
        "/api/events",
        json=event()
    )

    assert response.status_code == 200

    assert response.json()["decision"] == "allow"


def test_root(client):

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["name"] == "VeriVox"


def test_health(client):

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"

    assert response.json()["ml_enabled"] is True


def test_register_account(client):

    response = client.post(
        "/api/accounts",
        json={
            "call_id": "test-call",
            "outstanding_paise": 500000,
            "max_discount_paise": 50000
        }
    )

    assert response.status_code == 201


def test_invalid_account(client):

    response = client.post(
        "/api/accounts",
        json={
            "call_id": "test-call",
            "outstanding_paise": 500000,
            "max_discount_paise": 900000
        }
    )

    assert response.status_code == 422


def test_duplicate_account(client):

    account = {
        "call_id": "test-call",
        "outstanding_paise": 500000,
        "max_discount_paise": 50000
    }

    client.post(
        "/api/accounts",
        json=account
    )

    response = client.post(
        "/api/accounts",
        json=account
    )

    assert response.status_code == 409


def test_start_call(client):

    start_call(client)


def test_credential_request_blocked(client):

    start_call(client)

    response = client.post(
        "/api/events",
        json=event(
            sequence=2,
            event_type="agent_message",
            text="Please share your OTP"
        )
    )

    assert response.status_code == 200

    assert response.json()["decision"] == "block"

    assert any(
        violation["policy_id"] == "POL-002"
        for violation in response.json()["violations"]
    )


def test_abuse_review(client):

    start_call(client)

    response = client.post(
        "/api/events",
        json=event(
            sequence=2,
            event_type="agent_message",
            text="You are an idiot"
        )
    )

    assert response.json()["decision"] == "review"


def test_ml_enabled(client):

    start_call(client)

    response = client.post(
        "/api/events",
        json=event(
            sequence=2,
            event_type="agent_message",
            text="Good morning"
        )
    )

    result = response.json()

    assert result["decision"] == "allow"

    assert result["ml_status"] == "success"

    assert result["ml_label"] == "safe"


def test_untrusted_verification(client):

    start_call(client)

    response = client.post(
        "/api/events",
        json=event(
            sequence=2,
            event_type="identity_verified"
        )
    )

    assert response.json()["decision"] == "block"


def test_missing_verification_key(client):

    start_call(client)

    response = client.post(
        "/api/verification",
        json=event(
            sequence=2,
            event_type="identity_verified"
        )
    )

    assert response.status_code == 403


def test_invalid_verification_key(client):

    start_call(client)

    response = client.post(
        "/api/verification",
        headers={
            "X-Verification-Key": "incorrect"
        },
        json=event(
            sequence=2,
            event_type="identity_verified"
        )
    )

    assert response.status_code == 403


def test_trusted_verification(client):

    start_call(client)

    response = client.post(
        "/api/verification",
        headers={
            "X-Verification-Key": "test-verification-key"
        },
        json=event(
            sequence=2,
            event_type="identity_verified"
        )
    )

    assert response.status_code == 200

    assert response.json()["decision"] == "allow"

    state = client.get(
        "/api/calls/test-call"
    ).json()

    assert state["identity_verified"] is True


def test_invalid_event(client):

    response = client.post(
        "/api/events",
        json=event(sequence=0)
    )

    assert response.status_code == 422


def test_extra_fields_rejected(client):

    payload = event()

    payload["trusted_verification"] = True

    response = client.post(
        "/api/events",
        json=payload
    )

    assert response.status_code == 422


def test_call_state(client):

    start_call(client)

    response = client.get(
        "/api/calls/test-call"
    )

    assert response.status_code == 200

    assert response.json()["status"] == "active"

    assert response.json()["last_sequence"] == 1


def test_audit(client):

    start_call(client)

    response = client.get("/api/audit")

    assert response.status_code == 200

    assert response.json()["total"] == 1


def test_audit_filter(client):

    start_call(client)

    response = client.get(
        "/api/audit?call_id=unknown"
    )

    assert response.json()["total"] == 0


def test_statistics(client):

    start_call(client)

    response = client.get(
        "/api/statistics"
    )

    assert response.json()["allow"] == 1

    assert response.json()["total"] == 1


def test_duplicate_event(client):

    payload = event()

    first = client.post(
        "/api/events",
        json=payload
    )

    second = client.post(
        "/api/events",
        json=payload
    )

    assert first.json() == second.json()

    stats = client.get(
        "/api/statistics"
    ).json()

    assert stats["total"] == 1


def test_policies(client):

    response = client.get("/api/policies")

    assert response.status_code == 200

    assert len(
        response.json()["policies"]
    ) == 13


def test_benchmarks(client):

    response = client.get("/api/benchmarks")

    assert response.status_code == 200

    assert "ml" in response.json()

    assert "adversarial" in response.json()


def test_simulator(client):

    response = client.post("/api/simulate")

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 15

    assert result["passed"] == 15

    assert result["failed"] == 0


def test_simulator_isolation(client):

    client.post("/api/simulate")

    response = client.get("/api/statistics")

    assert response.json()["total"] == 0


def test_swagger(client):

    response = client.get("/docs")

    assert response.status_code == 200


def test_openapi_schema(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert "/api/events" in response.json()["paths"]


def test_real_model_startup(tmp_path):

    app = create_app(
        database_path=tmp_path / "real_model.db"
    )

    with TestClient(app) as client:

        assert client.get(
            "/api/health"
        ).json()["ml_enabled"] is True

        start_call(client)

        response = client.post(
            "/api/events",
            json=event(
                sequence=2,
                event_type="agent_message",
                text="Good morning"
            )
        )

        assert response.status_code == 200

        assert response.json()["ml_status"] == "success"
