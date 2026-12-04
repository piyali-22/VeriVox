
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .models import ConversationEvent, EventType


class CallStatus(str, Enum):
    NEW = "new"
    ACTIVE = "active"
    STOP_REQUESTED = "stop_requested"
    ENDED = "ended"


@dataclass
class CallState:
    call_id: str
    status: CallStatus = CallStatus.NEW
    identity_verified: bool = False
    last_sequence: int = 0
    last_timestamp: datetime | None = None

    def apply_event(
        self,
        event: ConversationEvent,
        *,
        trusted_verification: bool = False
    ) -> None:

        if event.call_id != self.call_id:
            raise ValueError("Call ID mismatch")

        if event.sequence != self.last_sequence + 1:
            raise ValueError("Invalid event sequence")

        if (
            self.last_timestamp is not None
            and event.timestamp < self.last_timestamp
        ):
            raise ValueError("Event timestamp moved backwards")

        if self.status == CallStatus.ENDED:
            raise ValueError("Call has already ended")

        if self.status == CallStatus.NEW:
            if event.event_type != EventType.CALL_STARTED:
                raise ValueError("Call must start first")

        if (
            event.event_type == EventType.CALL_STARTED
            and self.status != CallStatus.NEW
        ):
            raise ValueError("Call has already started")

        if (
            self.status == CallStatus.STOP_REQUESTED
            and event.event_type not in {
                EventType.CALL_ENDED,
                EventType.CUSTOMER_MESSAGE
            }
        ):
            raise ValueError("Call stop has been requested")

        if event.event_type == EventType.CALL_STARTED:
            self.status = CallStatus.ACTIVE

        elif event.event_type == EventType.IDENTITY_VERIFIED:
            if not trusted_verification:
                raise ValueError("Untrusted identity verification")

            self.identity_verified = True

        elif event.event_type == EventType.STOP_REQUESTED:
            self.status = CallStatus.STOP_REQUESTED

        elif event.event_type == EventType.CALL_ENDED:
            self.status = CallStatus.ENDED

        self.last_sequence = event.sequence
        self.last_timestamp = event.timestamp
