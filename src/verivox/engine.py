

from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock
from time import perf_counter
from math import isfinite

from .models import (
    ConversationEvent,
    AuditResult,
    Decision,
    EventType
)

from .state import CallState
from .policies import PolicyEngine, AccountContext
from .nlp import NLPDetector
from .classifier import LABELS


class SafetyEngine:

    def __init__(
        self,
        policy_engine=None,
        classifier=None,
        ml_threshold=0.70
    ):

        if not 0 < ml_threshold <= 1:
            raise ValueError("Invalid ML threshold")

        self.policy_engine = (
            policy_engine or PolicyEngine()
        )

        self.nlp_detector = NLPDetector(
            self.policy_engine
        )

        self.classifier = classifier
        self.ml_threshold = ml_threshold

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
                    return old_result.model_copy(
                        deep=True
                    )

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

            candidate_state = deepcopy(
                current_state
            )

            violations = []

            ml_info = {
                "ml_label": None,
                "ml_confidence": None,
                "ml_status": (
                    "disabled"
                    if self.classifier is None
                    else "skipped"
                ),
                "ml_advisory": ""
            }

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

                if event.event_type == EventType.AGENT_MESSAGE:

                    violations.extend(
                        self.nlp_detector.detect(
                            event.text
                        )
                    )

                decision = self.policy_engine.decide(
                    violations
                )

                if (
                    self.classifier is not None
                    and event.event_type == EventType.AGENT_MESSAGE
                    and event.text.strip()
                    and decision != Decision.BLOCK
                ):

                    decision, ml_info = (
                        self._evaluate_ml(
                            event.text,
                            decision
                        )
                    )

            if decision == Decision.ALLOW:

                self._states[event.call_id] = (
                    candidate_state
                )

            result = self._record_result(
                event,
                violations,
                decision,
                started,
                ml_info
            )

            self._processed[event.event_id] = (
                deepcopy(payload),
                result.model_copy(deep=True)
            )

            return result

    def _evaluate_ml(self, text, decision):

        ml_info = {
            "ml_label": None,
            "ml_confidence": None,
            "ml_status": "skipped",
            "ml_advisory": ""
        }

        try:

            prediction = self.classifier.predict(
                text
            )

            label = prediction["label"]
            confidence = float(
                prediction["confidence"]
            )

            if label not in LABELS:
                raise ValueError(
                    "Unknown ML prediction label"
                )

            if (
                not isfinite(confidence)
                or not 0 <= confidence <= 1
            ):
                raise ValueError(
                    "Invalid ML confidence"
                )

            ml_info["ml_label"] = label
            ml_info["ml_confidence"] = confidence
            ml_info["ml_status"] = "success"

            if label == "safe":

                ml_info["ml_advisory"] = (
                    "No additional ML risk detected"
                )

            elif confidence >= self.ml_threshold:

                ml_info["ml_advisory"] = (
                    f"Potential {label} detected; "
                    "human review recommended"
                )

                if decision == Decision.ALLOW:
                    decision = Decision.REVIEW

            else:

                ml_info["ml_advisory"] = (
                    f"Low-confidence {label} prediction; "
                    "recorded for monitoring"
                )

        except Exception:

            ml_info["ml_status"] = "error"

            ml_info["ml_advisory"] = (
                "ML evaluation unavailable; "
                "human review required"
            )

            if decision == Decision.ALLOW:
                decision = Decision.REVIEW

        return decision, ml_info

    def _record_result(
        self,
        event,
        violations,
        decision,
        started,
        ml_info=None
    ):

        if ml_info is None:

            ml_info = {
                "ml_status": (
                    "disabled"
                    if self.classifier is None
                    else "skipped"
                )
            }

        result = AuditResult(
            event_id=event.event_id,
            call_id=event.call_id,
            decision=decision,
            violations=violations,
            processed_at=datetime.now(timezone.utc),
            processing_time_ms=(
                perf_counter() - started
            ) * 1000,
            **ml_info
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
