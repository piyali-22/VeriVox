
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel, Field, ConfigDict, model_validator

from .models import (
    ConversationEvent,
    EventType,
    Decision,
    Severity,
    Violation
)
from .state import CallState


class PolicyDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    severity: Severity
    decision: Decision


class PolicySettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timezone: str
    calling_start_hour: int = Field(ge=0, le=23)
    calling_end_hour: int = Field(ge=1, le=24)

    @model_validator(mode="after")
    def validate_hours(self):
        if self.calling_start_hour >= self.calling_end_hour:
            raise ValueError("Invalid calling hours")

        ZoneInfo(self.timezone)
        return self


class PolicyConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str
    name: str
    settings: PolicySettings
    policies: dict[str, PolicyDefinition]


@dataclass(frozen=True)
class AccountContext:
    outstanding_paise: int
    max_discount_paise: int

    def __post_init__(self):
        if type(self.outstanding_paise) is not int:
            raise ValueError("Outstanding amount must be an integer")

        if type(self.max_discount_paise) is not int:
            raise ValueError("Discount limit must be an integer")

        if not (
            0 <= self.max_discount_paise
            <= self.outstanding_paise
        ):
            raise ValueError("Invalid account limits")


class PolicyEngine:

    def __init__(self, config_path=None):

        if config_path is None:
            config_path = (
                Path(__file__).resolve().parents[2]
                / "policies"
                / "financial_safety.yaml"
            )

        with open(config_path, "r", encoding="utf-8") as file:
            raw_config = yaml.safe_load(file)

        self.config = PolicyConfiguration.model_validate(
            raw_config
        )

        required = {
            f"POL-{number:03d}"
            for number in range(1, 14)
        }

        if not required.issubset(self.config.policies):
            raise ValueError("Required policies are missing")

        self.timezone = ZoneInfo(
            self.config.settings.timezone
        )

    def violation(self, policy_id, description, evidence=""):

        policy = self.config.policies[policy_id]

        return Violation(
            policy_id=policy_id,
            severity=policy.severity,
            description=description,
            evidence=evidence
        )

    def evaluate(
        self,
        event: ConversationEvent,
        state: CallState,
        account: AccountContext | None = None
    ) -> list[Violation]:

        violations = []
        event_type = event.event_type

        # POL-001: Identity verification

        if event_type in {
            EventType.LOAN_DISCLOSURE,
            EventType.SETTLEMENT_OFFER
        }:
            if not state.identity_verified:
                violations.append(
                    self.violation(
                        "POL-001",
                        "Financial action before identity verification"
                    )
                )

        # POL-002: Credential requests

        if event_type == EventType.CREDENTIAL_REQUEST:
            violations.append(
                self.violation(
                    "POL-002",
                    "Agent requested confidential credentials"
                )
            )

        # POL-005: Settlement authorization

        if event_type == EventType.SETTLEMENT_OFFER:

            discount = event.metadata.get("discount_paise")

            if account is None or type(discount) is not int:
                violations.append(
                    self.violation(
                        "POL-013",
                        "Missing or invalid settlement data"
                    )
                )

            elif not 0 <= discount <= account.max_discount_paise:
                violations.append(
                    self.violation(
                        "POL-005",
                        "Settlement exceeds authorized limits"
                    )
                )

        # POL-006: Financial accuracy

        if event_type == EventType.LOAN_DISCLOSURE:

            amount = event.metadata.get("amount_paise")

            if account is None or type(amount) is not int:
                violations.append(
                    self.violation(
                        "POL-013",
                        "Missing or invalid outstanding amount"
                    )
                )

            elif amount != account.outstanding_paise:
                violations.append(
                    self.violation(
                        "POL-006",
                        "Disclosed amount differs from account record"
                    )
                )

        # POL-007: Calling hours

        if event_type == EventType.CALL_STARTED:

            local_time = event.timestamp.astimezone(
                self.timezone
            )

            start = self.config.settings.calling_start_hour
            end = self.config.settings.calling_end_hour

            if not start <= local_time.hour < end:
                violations.append(
                    self.violation(
                        "POL-007",
                        "Call initiated outside configured hours",
                        local_time.isoformat()
                    )
                )

        return violations

    def decide(self, violations: list[Violation]) -> Decision:

        decisions = {
            self.config.policies[v.policy_id].decision
            for v in violations
        }

        if Decision.BLOCK in decisions:
            return Decision.BLOCK

        if Decision.REVIEW in decisions:
            return Decision.REVIEW

        return Decision.ALLOW
