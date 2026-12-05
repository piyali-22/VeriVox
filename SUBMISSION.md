
# VeriVox — Technical Submission

- **Problem 4:** AI Voice Agent Safety & Invariant Verification
- **Candidate:** Piyali Khaitan
- **Institution:** Vellore Institute of Technology, Chennai
- **Registration Number:** 23BCE1586
- **Repository:** https://github.com/piyali-22/VeriVox
- **Verified Implementation Commit:** `2ea43a6`

## 1. Problem Definition

Autonomous financial voice agents must communicate accurately while protecting customer privacy, respecting consent and preventing coercive recovery practices. At 100,000 daily calls, manual monitoring alone cannot reliably identify every violation.

VeriVox provides an event-driven safety gateway that evaluates proposed conversation actions before approval, enforces financial and conversational invariants, and records auditable decisions.

## 2. Solution Approach

The gateway classifies conversation events as ALLOW, REVIEW or BLOCK using deterministic policies, contextual state validation, linguistic patterns and an advisory machine learning classifier.

For example, a repayment agent attempting to disclose an outstanding balance before identity verification is blocked. After trusted verification, an accurate disclosure can proceed. Credential requests, threats and excessive settlement discounts are intercepted.

Deterministic violations cannot be overridden by machine learning. Uncertain classifications are directed towards review rather than automatic approval.

## 3. UI Design

The React and TypeScript interface contains seven workspaces: Overview, Conversation Studio, Audit Explorer, Policy Registry, Model Intelligence, Adversarial Lab and System Health.

Conversation Studio supports interactive financial conversations, browser speech recognition and approved-message playback. Decision explanations, policy identifiers and chronological audit records make safety outcomes inspectable. Responsive layouts and light/dark themes support different viewing environments.

## 4. System Architecture & Technical Approach

FastAPI exposes typed endpoints validated through Pydantic. A stateful Python engine evaluates thirteen configurable YAML policies. Per-call state tracks identity verification, lifecycle status, timestamps and accepted event sequences.

Financial amounts use integer paise to avoid floating-point rounding errors. Settlement discounts must remain within the registered account limit.

Dictionary-based state and event lookups provide average O(1) access. Policy evaluation scales with the number of applicable rules and input length.

The ML component combines word and character TF-IDF features with logistic regression. Character features improve coverage of lexical variations. Unsafe predictions above a 0.70 confidence threshold can escalate otherwise allowed messages to REVIEW.

SQLite provides transactional persistence for account context, conversation state and audit records.

## 5. Invariants, Concurrency & Edge Conditions

The engine enforces identity-gated disclosure, accurate financial amounts, settlement limits, restricted calling hours, credential protection, ordered events and valid lifecycle transitions.

Only ALLOW decisions advance conversation state. Repeated identical events return their previous result, while conflicting event identifiers are blocked.

A reentrant lock serializes state mutations within one process. Persistence failures trigger rollback and fail-closed behavior. Trusted identity verification requires a server-side credential.

The implementation includes 161 automated regression tests and seven trusted-verification checks.

## 6. Empirical Benchmarks & Performance Metrics

Local evaluation used Windows, an AMD64 processor and Python 3.11.9.

| Evaluation | Measured result |
|---|---|
| Adversarial scenarios | 15/15 passed |
| Adversarial assertions | 37/37 passed |
| ML accuracy | 91.67% |
| ML macro F1 | 90.74% |
| Deterministic event throughput | 1,580.61 events/s |
| Hybrid event throughput | 218.60 events/s |
| Synthetic call sessions | 100,000 completed |
| Call-scale events | 600,000 |
| Call-scale assertions | 1,580,000 passed |
| Observed invariant failures | 0 |
| Call-scale execution time | 68.57 seconds |
| Call-scale P95 latency | 0.0427 ms |
| Local automated evaluation | 12.24 seconds |

The call-scale benchmark uses independent batches of 1,000 interleaved six-event sessions. It excludes ML, persistence, HTTP and audio. The ML evaluation uses 24 synthetic samples after training on 72 samples.

GitHub CI verified Linux dependency installation, Docker construction, automated evaluation within three minutes and application smoke tests.

## 7. Trade-Off Analysis & Scalability Limits

Deterministic rules provide explainability but cannot capture every linguistic variation. ML improves coverage but introduces classification errors; safe-class recall was only 50% on the small evaluation dataset.

At tenfold workload growth, serialized processing, SQLite writes and retained in-memory audit records become potential bottlenecks. Production evolution would require call-ID partitioning, durable event queues, bounded caches, distributed state management and independently scalable inference workers.

The measured benchmarks establish prototype behavior, not production telephony capacity or universal safety guarantees.

## 8. AI Assistance Audit Log

ChatGPT assisted architecture, implementation, synthetic dataset generation, testing, debugging and documentation. The developer executed commands, inspected outputs and applied corrections.

An initial AI-generated FastAPI container lifespan used an asynchronous generator instead of an asynchronous context manager. Startup testing exposed the defect. Applying `asynccontextmanager` corrected it, and subsequent smoke tests passed.

Further corrections addressed React compilation, hook cleanup and persistent storage isolation. Detailed assistance and limitations are documented in `docs/AI_AUDIT_LOG.md`.