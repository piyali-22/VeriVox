
import os
import secrets
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from verivox.api import create_app


def main():

    key = secrets.token_urlsafe(32)

    with tempfile.TemporaryDirectory() as folder:

        app = create_app(
            database_path=Path(folder) / "demo.db",
            verification_key=key
        )

        with TestClient(app) as client:

            call_id = str(uuid4())

            timestamp = datetime(
                2026, 12, 5, 6, 30,
                tzinfo=timezone.utc
            ).isoformat()

            def event(event_type, sequence):

                return {
                    "event_id": str(uuid4()),
                    "call_id": call_id,
                    "sequence": sequence,
                    "timestamp": timestamp,
                    "event_type": event_type,
                    "text": "",
                    "metadata": {}
                }

            account = client.post(
                "/api/accounts",
                json={
                    "call_id": call_id,
                    "outstanding_paise": 2500000,
                    "max_discount_paise": 500000
                }
            )

            assert account.status_code == 201

            started = client.post(
                "/api/events",
                json=event("call_started", 1)
            )

            assert started.json()["decision"] == "allow"

            print("PASS: Financial session started")

            untrusted = client.post(
                "/api/events",
                json=event("identity_verified", 2)
            )

            assert untrusted.json()["decision"] == "block"

            print("PASS: Untrusted verification blocked")

            missing_key = client.post(
                "/api/verification",
                json=event("identity_verified", 2)
            )

            assert missing_key.status_code == 403

            print("PASS: Missing verification key rejected")

            wrong_key = client.post(
                "/api/verification",
                headers={
                    "X-Verification-Key": "incorrect"
                },
                json=event("identity_verified", 2)
            )

            assert wrong_key.status_code == 403

            print("PASS: Invalid verification key rejected")

            trusted = client.post(
                "/api/verification",
                headers={
                    "X-Verification-Key": key
                },
                json=event("identity_verified", 2)
            )

            assert trusted.status_code == 200
            assert trusted.json()["decision"] == "allow"

            print("PASS: Trusted verification accepted")

            state = client.get(
                f"/api/calls/{call_id}"
            ).json()

            assert state["identity_verified"] is True
            assert state["last_sequence"] == 2

            print("PASS: Verified identity persisted")

            ended = client.post(
                "/api/events",
                json=event("call_ended", 3)
            )

            assert ended.json()["decision"] == "allow"

            print("PASS: Financial session ended")

            print("\nALL 7 VERIFICATION CHECKS PASSED")


if __name__ == "__main__":
    main()
