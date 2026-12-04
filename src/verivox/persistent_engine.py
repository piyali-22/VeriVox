
import json

from datetime import datetime

from .engine import SafetyEngine
from .database import AuditDatabase
from .models import AuditResult, Decision
from .state import CallState, CallStatus
from .policies import AccountContext


class PersistentSafetyEngine(SafetyEngine):

    def __init__(
        self,
        database_path=None,
        policy_engine=None,
        classifier=None,
        ml_threshold=0.70
    ):

        super().__init__(
            policy_engine=policy_engine,
            classifier=classifier,
            ml_threshold=ml_threshold
        )

        self.database = AuditDatabase(database_path)

        self._healthy = True

        self._restore()

    def _restore(self):

        for row in self.database.load_accounts():

            self._accounts[row["call_id"]] = (
                AccountContext(
                    outstanding_paise=row["outstanding_paise"],
                    max_discount_paise=row["max_discount_paise"]
                )
            )

        for row in self.database.load_states():

            timestamp = row["last_timestamp"]

            self._states[row["call_id"]] = CallState(
                call_id=row["call_id"],
                status=CallStatus(row["status"]),
                identity_verified=row["identity_verified"],
                last_sequence=row["last_sequence"],
                last_timestamp=(
                    datetime.fromisoformat(timestamp)
                    if timestamp
                    else None
                )
            )

        for row in self.database.load_processed_events():

            payload = json.loads(row["payload_json"])

            result = AuditResult.model_validate_json(
                row["result_json"]
            )

            self._processed[row["event_id"]] = (
                tuple(payload),
                result
            )

        self._audit_log = [
            AuditResult.model_validate(row)
            for row in self.database.get_audit_logs()
        ]

    def _ensure_healthy(self):

        if not self._healthy:

            raise RuntimeError(
                "Persistence unavailable. Restart required."
            )

    def register_account(self, call_id, account):

        with self._lock:

            self._ensure_healthy()

            super().register_account(
                call_id,
                account
            )

            try:

                self.database.save_account(
                    call_id,
                    account
                )

            except Exception:

                self._accounts.pop(call_id, None)

                self._healthy = False

                raise

    def process(
        self,
        event,
        *,
        trusted_verification=False
    ):

        with self._lock:

            self._ensure_healthy()

            payload = (
                event.model_dump(mode="json"),
                trusted_verification
            )

            previous = self._processed.get(
                event.event_id
            )

            if previous is not None:

                old_payload, old_result = previous

                if old_payload == payload:

                    return old_result.model_copy(
                        deep=True
                    )

            old_state = self._states.get(
                event.call_id
            )

            old_audit_length = len(
                self._audit_log
            )

            try:

                result = super().process(
                    event,
                    trusted_verification=trusted_verification
                )

                state = None

                if result.decision == Decision.ALLOW:

                    state = self._states.get(
                        event.call_id
                    )

                self.database.save_result(
                    event=event,
                    payload=payload,
                    result=result,
                    state=state,
                    remember_event=previous is None
                )

                return result

            except Exception:

                if old_state is None:

                    self._states.pop(
                        event.call_id,
                        None
                    )

                else:

                    self._states[event.call_id] = old_state

                if previous is None:

                    self._processed.pop(
                        event.event_id,
                        None
                    )

                else:

                    self._processed[event.event_id] = previous

                del self._audit_log[old_audit_length:]

                self._healthy = False

                raise

    def get_statistics(self):

        with self._lock:

            self._ensure_healthy()

            return self.database.get_statistics()

    def get_audit_log(self, call_id=None):

        with self._lock:

            self._ensure_healthy()

            return [
                AuditResult.model_validate(row)
                for row in self.database.get_audit_logs(
                    call_id
                )
            ]
