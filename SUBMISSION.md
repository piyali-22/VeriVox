
# VeriVox — Challenge Submission

## Project Information

**Project:** VeriVox

**Challenge:** Yubi Campus Engineering Challenge

**Problem:** Problem 4 — Financial Voice Agent Safety

**Developer:** Piyali

**Institution:** Vellore Institute of Technology, Chennai

## Executive Summary

VeriVox is a state-aware safety gateway for autonomous
financial voice agents.

The system evaluates proposed conversation events against
financial constraints, identity verification requirements,
conversation lifecycle rules and language safety checks.

A hybrid architecture combines deterministic policies with
advisory machine learning to produce ALLOW, REVIEW or BLOCK
decisions.

The application provides an interactive demonstration
environment, persistent audit records, policy inspection,
adversarial testing and performance transparency.

## Proposed Solution

Instead of relying exclusively on an AI model to determine
whether a financial conversation is safe, VeriVox separates
hard financial constraints from probabilistic language
classification.

Deterministic policy violations cannot be overridden by
the classifier.

Only allowed events advance the accepted conversation state.

## Implemented Deliverables

- Configurable financial safety policy engine.
- Conversation state and sequence verification.
- Trusted identity verification mechanism.
- Financial amount and settlement validation.
- Rule-based NLP safety checks.
- Advisory machine learning classifier.
- Persistent audit and conversation storage.
- Interactive React demonstration application.
- Browser speech recognition and approved playback.
- Adversarial scenario simulator.
- Performance benchmarking.
- Docker packaging and CI configuration.

## Technical Results

| Evaluation | Recorded result |
|---|---|
| Backend regression tests | 161 passed |
| Trusted verification checks | 7 passed |
| Adversarial scenarios | 15/15 passed |
| Adversarial assertions | 37/37 passed |
| Deterministic benchmark | 100,000 events |
| Hybrid benchmark | 10,000 events |
| Deterministic throughput | 1,580.61 events/sec |
| Hybrid throughput | 218.60 events/sec |
| Deterministic P95 latency | 0.3143 ms |
| Hybrid P95 latency | 5.8843 ms |
| ML evaluation accuracy | 91.67% |
| ML macro F1 | 90.74% |
| Frontend lint | Passed |
| Frontend production build | Passed |

## Demonstration Workflow

1. Open the Overview workspace.
2. Start a synthetic financial conversation.
3. Submit a normal agent greeting.
4. Inspect the safety decision and explanation.
5. Submit a confidential credential request.
6. Observe the blocking decision.
7. Submit an abusive or suspicious message.
8. Observe the review outcome.
9. Inspect the persistent audit records.
10. Run the isolated adversarial simulation.
11. Examine model evaluation results.
12. Review performance measurements in System Health.

## Reproducibility

Installation and execution instructions are provided in README.md.

The repository includes source code, dependency specifications,
policy configuration, synthetic datasets, model artifacts,
benchmark results and automated tests.

Docker and GitHub Actions configuration are included.

## Limitations

VeriVox is a controlled engineering prototype rather than a
production financial compliance platform.

The ML dataset is synthetic and small. The performance benchmark
excludes network transport, database persistence and voice
processing.

The prototype does not integrate with real financial accounts
or live telephony infrastructure.

Docker execution has not been locally verified.

## AI Assistance

AI-assisted development was used for implementation,
debugging, testing and documentation.

A detailed disclosure is provided in docs/AI_AUDIT_LOG.md.

## Conclusion

VeriVox demonstrates how deterministic financial constraints,
conversation-state verification and advisory language
classification can be combined into an inspectable safety
gateway for autonomous financial voice agents.

The project emphasizes reproducible evaluation, explicit
decision outcomes and transparent reporting of limitations.
