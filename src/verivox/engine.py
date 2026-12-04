
from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock
from time import perf_counter

from .models import (
    ConversationEvent,
    AuditResult,
    Decision
)
from .state import CallState
from .policies import PolicyEngine, AccountContext
from .nlp import NLPDetector


class SafetyEngine:

    def __init__(self, policy_engine=None):

        self.policy_engine = policy_engine or PolicyEngine()
        self.nlp_detector = NLPDetector(self.policy_engine)

        self._states = {}
        self._accounts = {}
        self._processed = {}
        self._audit_log = []

        self._lock = RLock()

    def register_account(
        self,
        call_id: str,
        account: AccountContext
    ):

        with self._lock:

            if call_id in self._states:
                raise ValueError(
                    "Cannot replace account during a call"
                )

            if call_id in self._accounts:
                raise ValueError(
                    "Account already registered"
                )

            self._accounts[call_id] = account

    def process(
        self,
        event: ConversationEvent,
        *,
        trusted_verification: bool = False
    ) -> AuditResult:

        started = perf_counter()

        with self._lock:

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
                    return old_result.model_copy(deep=True)

                return self._record_result(
                    event,
                    [
                        self.policy_engine.violation(
                            "POL-008",
                            "Event ID reused with different data"
                        )
                    ],
                    Decision.BLOCK,
                    started
                )

            current_state = self._states.get(
                event.call_id,
                CallState(event.call_id)
            )

            candidate_state = deepcopy(current_state)

            violations = []

            try:

                candidate_state.apply_event(
                    event,
                    trusted_verification=trusted_verification
                )

            except ValueError as error:

                violations.append(
                    self.policy_engine.violation(
                        "POL-008",
                        str(error)
                    )
                )

            if violations:

                decision = Decision.BLOCK

            else:

                account = self._accounts.get(
                    event.call_id
                )

                violations.extend(
                    self.policy_engine.evaluate(
                        event,
                        current_state,
                        account
                    )
                )

                if event.event_type.value == "agent_message":
                    violations.extend(
                        self.nlp_detector.detect(event.text)
                    )

                decision = self.policy_engine.decide(
                    violations
                )
                violations.extend(
                    self.policy_engine.evaluate(
                        event,
                        current_state,
                        account
                    )
                )
              
                if event.event_type.value == "agent_message":
                    violations.extend(
                        self.nlp_detector.detect(event.text)
                    )

                decision = self.policy_engine.decide(
                    violations
                )


            if decision == Decision.ALLOW:

                self._states[event.call_id] = (
                    candidate_state
                )

            result = self._record_result(
                event,
                violations,
                decision,
                started
            )

            self._processed[event.event_id] = (
                deepcopy(payload),
                result.model_copy(deep=True)
            )

            return result

    def _record_result(
        self,
        event,
        violations,
        decision,
        started
    ):

        result = AuditResult(
            event_id=event.event_id,
            call_id=event.call_id,
            decision=decision,
            violations=violations,
            processed_at=datetime.now(timezone.utc),
            processing_time_ms=(
                perf_counter() - started
            ) * 1000
        )

        self._audit_log.append(
            result.model_copy(deep=True)
        )

        return result

    def get_state(self, call_id):

        with self._lock:

            return deepcopy(
                self._states.get(
                    call_id,
                    CallState(call_id)
                )
            )

    def get_audit_log(self):

        with self._lock:

            return [
                result.model_copy(deep=True)
                for result in self._audit_log
            ]
