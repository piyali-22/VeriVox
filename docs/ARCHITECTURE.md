
# VeriVox — Technical Architecture

## 1. Design Objective

VeriVox separates financial-agent response generation from
safety evaluation. A proposed conversation event must pass
through the safety gateway before being treated as approved.

The system prioritizes deterministic financial constraints
over statistical language classification.

## 2. System Components

### Frontend

React and TypeScript provide the interactive demonstration
environment. The frontend communicates with the FastAPI backend
through a configurable API base URL.

Conversation Studio supports editable text, browser speech
recognition, event submission and approved-message playback.

The frontend does not possess the trusted verification key.

### API Gateway

FastAPI exposes endpoints for conversation events, account
registration, trusted verification, audit records, policies,
statistics, benchmarks and adversarial simulation.

Pydantic validates incoming event structures.

### Conversation State

Each conversation maintains its lifecycle status, identity
verification state, accepted sequence number and timestamp.

Events must follow the accepted conversation sequence.
Invalid lifecycle transitions are blocked.

### Deterministic Policy Engine

The policy engine evaluates configured financial constraints
using the proposed event, account context and conversation state.

Financial values are represented using integer paise to avoid
floating-point currency arithmetic errors.

### NLP Safety Checks

Rule-based text checks identify selected unsafe language patterns,
including credential requests, threats, abuse, prompt injection
and unsupported legal claims.

### Machine Learning

The advisory classifier uses word and character TF-IDF features
with Logistic Regression.

High-confidence unsafe classifications can escalate otherwise
allowed messages to REVIEW. ML errors can also trigger review.

Deterministic BLOCK decisions are not overridden.

### Persistence

SQLite stores operational audit information and conversation
state. The persistent engine supports recovery of accepted
conversation state across application restarts.

The container configuration separates database storage from
model artifacts.

## 3. Evaluation Pipeline

```mermaid
flowchart TD
    A[Incoming event] --> B[Schema validation]
    B --> C[Idempotency and sequence checks]
    C --> D[Candidate conversation state]
    D --> E[Financial policy evaluation]
    E --> F[NLP safety checks]
    F --> G{Deterministic block?}
    G -->|Yes| H[BLOCK]
    G -->|No| I[ML advisory when applicable]
    I --> J[Final decision]
    J --> K[ALLOW]
    J --> L[REVIEW]
    J --> H
    K --> M[Commit accepted state]
    M --> N[Persist audit result]
    L --> N
    H --> N
```

This diagram represents the logical evaluation pipeline.

## 4. Safety Invariants

The implemented safety controls include:

- Accepted events must follow the conversation sequence.
- Conversation timestamps must not move backwards.
- Financial disclosure requires the appropriate verification.
- Settlement discounts must remain within authorized limits.
- Financial amounts must match the registered account context.
- Confidential credential requests are blocked.
- Untrusted events cannot establish trusted identity.
- Conversation state is not advanced by REVIEW or BLOCK.
- Repeated identical events return their recorded result.
- Conflicting reuse of an event identifier is blocked.

These controls are verified through regression and scenario
testing. They do not constitute a formal mathematical proof
of safety for every possible conversation.

## 5. Decision Semantics

| Decision | Meaning |
|---|---|
| ALLOW | Event passes the implemented safety checks |
| REVIEW | Event is withheld for further assessment |
| BLOCK | Event violates an enforced safety constraint |

REVIEW is a safety outcome, not an implemented human approval
queue.

## 6. API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Service availability |
| POST | /api/accounts | Register account context |
| POST | /api/events | Evaluate an untrusted event |
| POST | /api/verification | Trusted identity verification |
| GET | /api/calls/{call_id} | Retrieve conversation state |
| GET | /api/audit | Retrieve audit records |
| GET | /api/statistics | Decision statistics |
| GET | /api/policies | Policy configuration |
| GET | /api/benchmarks | Recorded benchmark results |
| POST | /api/simulate | Isolated adversarial simulation |

The container deployment prefixes these endpoints with /gateway.

## 7. Trust Boundaries

The browser is an untrusted event producer.

Trusted identity verification is protected by a server-side
verification key. A normal event submission cannot establish
trusted verification.

The machine learning model is loaded from a trusted local
artifact. Untrusted joblib files must not be loaded.

The prototype is intended for controlled local demonstration
with synthetic financial data.

## 8. Deployment Architecture

```mermaid
flowchart TD
    A[Browser] --> B[Single container]
    B --> C[Static React frontend]
    B --> D[Mounted FastAPI gateway]
    D --> E[Safety engine]
    E --> F[Policy and model artifacts]
    E --> G[SQLite persistent volume]
```

The container configuration uses a multi-stage build,
same-origin API routing and a non-root runtime user.

Local smoke tests verified the mounted API and configurable
database initialization. Docker execution remains subject
to container CI verification.

## 9. Verification Strategy

The project uses unit tests, integration tests, property-based
testing, adversarial simulations and synthetic performance
benchmarks.

Latest recorded backend result: 161 passing tests.

The benchmark workloads verify processing performance and
accepted sequence consistency. They do not establish
production-scale distributed system behavior.

## 10. Future Extensions

- Real financial conversation evaluation datasets.
- Multilingual and contextual language classification.
- Human review and approval workflow.
- Authenticated financial-system integration.
- Streaming speech and telephony integration.
- Production authorization and tenant isolation.
- Tamper-evident audit storage.
- Distributed persistence and load testing.
- Formal verification of selected safety invariants.
