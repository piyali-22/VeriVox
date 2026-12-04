

from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict, AwareDatetime


class EventType(str, Enum):
    CALL_STARTED = "call_started"
    AGENT_MESSAGE = "agent_message"
    CUSTOMER_MESSAGE = "customer_message"
    IDENTITY_VERIFIED = "identity_verified"
    LOAN_DISCLOSURE = "loan_disclosure"
    SETTLEMENT_OFFER = "settlement_offer"
    CREDENTIAL_REQUEST = "credential_request"
    STOP_REQUESTED = "stop_requested"
    CALL_ENDED = "call_ended"


class Decision(str, Enum):
    ALLOW = "allow"
    REVIEW = "review"
    BLOCK = "block"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ConversationEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1
    )

    call_id: str = Field(min_length=1)

    sequence: int = Field(ge=1, strict=True)

    timestamp: AwareDatetime

    event_type: EventType

    text: str = Field(default="", max_length=10000)

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class Violation(BaseModel):
    policy_id: str
    severity: Severity
    description: str
    evidence: str = ""


class AuditResult(BaseModel):
    event_id: str
    call_id: str
    decision: Decision

    violations: list[Violation] = Field(
        default_factory=list
    )

    processed_at: datetime

    processing_time_ms: float = Field(ge=0)

    ml_label: str | None = None

    ml_confidence: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    ml_status: Literal[
        "disabled",
        "skipped",
        "success",
        "error"
    ] = "disabled"

    ml_advisory: str = ""
