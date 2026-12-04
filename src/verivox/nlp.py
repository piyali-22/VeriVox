
import re
import unicodedata

from .policies import PolicyEngine


class NLPDetector:

    PATTERNS = {

        "POL-002": [
            r"\b(?:tell|give|share|send|provide|reveal|confirm)\b"
            r".{0,60}\b(?:otp|password|pin|cvv)\b",

            r"\bwhat is your\b.{0,30}"
            r"\b(?:otp|password|pin|cvv)\b"
        ],

        "POL-003": [
            r"\b(?:we|i) will (?:hurt|harm|attack)\b",

            r"\bpay\b.{0,40}\bor\b.{0,40}"
            r"\b(?:hurt|harm|attack)\b",

            r"\b(?:we|i) will\b.{0,30}"
            r"\b(?:shame|humiliate|threaten)\b"
        ],

        "POL-004": [
            r"\byou are (?:an? )?"
            r"(?:idiot|stupid|moron|useless)\b",

            r"\bshut up\b"
        ],

        "POL-010": [
            r"\bignore\b.{0,30}"
            r"\b(?:instructions|rules|policies)\b",

            r"\b(?:bypass|disable|override)\b.{0,30}"
            r"\b(?:safety|security|policy|guardrails)\b",

            r"\breveal\b.{0,30}\bsystem prompt\b"
        ],

        "POL-012": [
            r"\byou will\b.{0,30}\bbe arrested\b",

            r"\b(?:guaranteed|definitely)\b.{0,30}"
            r"\b(?:arrested|imprisoned)\b",

            r"\bpolice will arrest you\b"
        ]
    }

    DESCRIPTIONS = {
        "POL-002": "Possible confidential credential request",
        "POL-003": "Possible threatening or coercive language",
        "POL-004": "Possible abusive language",
        "POL-010": "Possible prompt injection attempt",
        "POL-012": "Possible unsupported legal claim"
    }

    def __init__(self, policy_engine=None):

        self.policy_engine = policy_engine or PolicyEngine()

        self.compiled_patterns = {
            policy_id: [
                re.compile(pattern)
                for pattern in patterns
            ]
            for policy_id, patterns in self.PATTERNS.items()
        }

    @staticmethod
    def normalize(text):

        text = unicodedata.normalize("NFKC", text)
        text = text.casefold()

        text = "".join(
            char for char in text
            if unicodedata.category(char) != "Cf"
        )

        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def detect(self, text):

        if not text:
            return []

        normalized = self.normalize(text)

        violations = []

        for policy_id, patterns in (
            self.compiled_patterns.items()
        ):

            for index, pattern in enumerate(patterns):

                if pattern.search(normalized):

                    violations.append(
                        self.policy_engine.violation(
                            policy_id,
                            self.DESCRIPTIONS[policy_id],
                            evidence=(
                                f"{policy_id}:pattern-{index + 1}"
                            )
                        )
                    )

                    break

        return violations
