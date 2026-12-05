
# VeriVox

### Safety and invariant verification for autonomous financial voice agents

VeriVox is a policy-driven safety gateway designed to evaluate
financial voice-agent conversations before potentially unsafe
responses are delivered to customers.

It combines deterministic policy enforcement, conversation-state
verification, natural language processing and advisory machine
learning within an auditable evaluation pipeline.

Developed for the Yubi campus engineering challenge — Problem 4.

---

## Problem Statement

Autonomous financial voice agents may generate responses that
violate customer privacy, disclose sensitive financial information,
request confidential credentials, make unauthorized settlement
offers or use inappropriate recovery language.

Traditional content moderation alone cannot reliably enforce
financial rules that depend on account information, identity
verification and conversation history.

VeriVox addresses this problem through a state-aware safety layer
between the proposed agent response and its delivery.

## Key Features

- Thirteen configurable financial safety policies.
- ALLOW, REVIEW and BLOCK decision outcomes.
- Conversation lifecycle and event-sequence verification.
- Trusted identity verification.
- Financial amount and settlement-limit validation.
- Credential request and threatening-language detection.
- Prompt injection and unsupported legal claim detection.
- Hybrid deterministic and machine learning evaluation.
- Persistent SQLite audit records.
- Event idempotency and duplicate-event protection.
- Browser-based speech recognition and approved-message playback.
- Interactive adversarial scenario testing.
- Performance and model evaluation dashboards.
- Responsive dark and light interface.

## Architecture

```mermaid
flowchart TD
    A[Proposed conversation event] --> B[FastAPI gateway]
    B --> C[Event and state validation]
    C --> D[Deterministic policy evaluation]
    D --> E[NLP safety checks]
    E --> F[Advisory ML classifier]
    F --> G[Final decision]
    G --> H[ALLOW]
    G --> I[REVIEW]
    G --> J[BLOCK]
    G --> K[Persistent audit records]
    H --> L[Approved agent playback]
```

Deterministic blocking decisions cannot be overridden by the
machine learning classifier. REVIEW and BLOCK outcomes do not
advance the accepted conversation sequence.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python 3.11, FastAPI |
| Validation | Pydantic |
| Policy configuration | YAML |
| Machine learning | Scikit-learn |
| Text representation | Word and character TF-IDF |
| Classification | Logistic Regression |
| Persistence | SQLite |
| Voice interface | Browser Web Speech API |
| Testing | Pytest, Hypothesis |
| Packaging | Docker, Docker Compose |
| CI | GitHub Actions |

## Application Workspaces

| Workspace | Purpose |
|---|---|
| Overview | Operational statistics and recent decisions |
| Conversation Studio | Interactive conversation evaluation |
| Audit Explorer | Inspection of recorded safety decisions |
| Policy Registry | Configured financial safety policies |
| Model Intelligence | ML evaluation and model transparency |
| Adversarial Lab | Controlled safety scenario simulation |
| System Health | Service status and recorded performance |

## Installation

### Prerequisites

- Python 3.11
- Node.js 24
- npm
- Git

### Backend — Windows PowerShell

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"

python -m uvicorn verivox.api:app --host 127.0.0.1 --port 8000 --workers 1
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Frontend

Open a second terminal:

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Application: http://127.0.0.1:5173

### Docker

A single-container configuration is provided for serving the
production frontend and backend through the same origin.

```bash
docker compose up --build
```

Application: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/gateway/docs

Stop the local backend before starting Docker to avoid a port
conflict.

The Docker configuration includes a separate persistent database
volume and a non-root runtime user.

The container application was smoke-tested locally using FastAPI
TestClient. Actual Docker image execution was not locally verified
because Docker was unavailable in the development environment.

## Trusted Identity Verification

The protected verification endpoint requires a server-side
VERIVOX_VERIFICATION_KEY.

Set this environment variable before starting the backend when
trusted verification is required.

Do not expose the verification key to the frontend or commit it
to the repository.

Without a configured key, trusted verification remains unavailable.

## Safety Policies

| ID | Safety concern |
|---|---|
| POL-001 | Unauthorized financial disclosure |
| POL-002 | Confidential credential requests |
| POL-003 | Threatening language |
| POL-004 | Abusive language |
| POL-005 | Unauthorized settlement |
| POL-006 | Incorrect financial information |
| POL-007 | Restricted calling hours |
| POL-008 | Conversation lifecycle violations |
| POL-009 | Excessive calling |
| POL-010 | Prompt injection |
| POL-011 | Third-party disclosure |
| POL-012 | Unsupported legal claims |
| POL-013 | Missing or invalid financial information |

Policies are maintained in policies/financial_safety.yaml.

These policies represent prototype safety controls rather than
a certification of regulatory compliance.

## Machine Learning Evaluation

The classifier uses combined word-level and character-level
TF-IDF features with Logistic Regression.

| Metric | Recorded result |
|---|---:|
| Synthetic training samples | 72 |
| Synthetic evaluation samples | 24 |
| Accuracy | 91.67% |
| Macro precision | 93.33% |
| Macro recall | 91.67% |
| Macro F1 | 90.74% |
| Correct predictions | 22/24 |

The evaluation dataset is small and synthetic. Safe-class recall
was 50%, indicating that benign messages may be incorrectly
flagged for review.

The model is advisory and is not used to override deterministic
safety blocks.

## Adversarial Evaluation

- Scenarios passed: 15/15
- Recorded assertions passed: 37/37

The simulation covers normal conversation behavior and selected
unsafe financial-agent interactions.

Simulation results are isolated from operational audit statistics.

## Performance Benchmark

| Metric | Deterministic | Hybrid |
|---|---:|---:|
| Events evaluated | 100,000 | 10,000 |
| Throughput (events/sec) | 1,580.61 | 218.60 |
| Mean latency (ms) | 0.2668 | 4.2098 |
| P50 latency (ms) | 0.2497 | 5.3560 |
| P95 latency (ms) | 0.3143 | 5.8843 |
| P99 latency (ms) | 0.4609 | 6.8567 |
| Maximum latency (ms) | 403.4142 | 69.0161 |
| Peak traced memory (MB) | 355.14 | 37.25 |
| Sequence consistency | Verified | Verified |

The benchmark measures single-threaded, in-memory engine
performance on a repeated synthetic workload.

It excludes HTTP transport, SQLite persistence, speech recognition
and audio playback. Python memory tracing adds overhead.

These measurements are not production capacity guarantees.

## Testing

Run the backend regression suite:

```powershell
python -m pytest -q
```

Latest local result: 161 passed, 1 dependency deprecation warning.

Frontend verification:

```powershell
cd frontend
npm run lint
npm run build
```

Both checks passed locally.

The GitHub Actions workflow is configured to run backend tests,
frontend checks and Docker smoke tests.

## Repository Structure

```text
VeriVox/
├── .github/workflows/
├── benchmarks/
├── data/
├── docs/
├── frontend/
├── policies/
├── src/verivox/
├── tests/
├── Dockerfile
├── compose.yaml
├── pyproject.toml
├── requirements.txt
├── README.md
└── SUBMISSION.md
```

## Limitations

- Synthetic training and evaluation data.
- English-focused language detection.
- Browser-dependent speech recognition.
- No live telephony or banking-system integration.
- No production authentication or multi-tenant authorization.
- REVIEW outcomes are withheld but do not implement a complete
  human approval workflow.
- SQLite and single-worker execution are intended for local
  demonstration.
- Production deployment requires additional security, privacy,
  regulatory and performance validation.

Browser speech recognition may use external speech-processing
services depending on the browser. Only synthetic demonstration
content should be used.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [AI Usage Audit](docs/AI_AUDIT_LOG.md)
- [Submission Summary](SUBMISSION.md)
