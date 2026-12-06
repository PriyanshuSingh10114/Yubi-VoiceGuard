Submission Header: Problem 4 — AI Voice Agent Safety & Invariant Verification

Candidate Name: [Verified full name required]

Institution & Roll Identifier: VIT Bhopal University | [Verified roll number required]

GitHub Repository Link: [Actual repository URL required]

Target Commit Hash: [Provide externally after freezing the submission commit]

## 1. Problem Definition

Financial voice agents need continuous, evidence-backed auditing at a target of 100,000 calls/day. Conversation claims alone cannot establish customer identity, consent or authority to commit funds.

## 2. Solution Approach with Use Case

VoiceGuard replays structured call evidence against a compiled YAML policy. In a complete trusted stream, a balance disclosure before authentication produces a confirmed finding that points to the disclosure. An uploaded authentication declaration cannot grant authorization. A sequence gap produces incomplete evidence unless the verifier has enough evidence to establish a violation.

## 3. User Interface Design

The operations console exposes persisted decisions, simulation jobs, policy rules, findings, benchmark runs and an evidence timeline. Operators can filter records and record review actions without altering the original finding.

## 4. System Architecture & Technical Approach

FastAPI accepts versioned events. An optional HMAC producer protocol binds requests to a tenant and event-type grants, with transactional nonce replay protection. Python replay allocates call-local state and resolves prerequisite checks in canonical order. SQLite WAL stores evidence, policy snapshots and audit revisions in transactions. React loads persisted data through REST and receives refresh notifications through SSE. The offline semantic baseline requests review for heuristic text signals.

## 5. Invariants, Concurrency & Edge Conditions

Tenant-scoped identities and unique sequence slots reject conflicting retries. Duplicate delivery produces no duplicate logical event. Reordering triggers full replay under the call's pinned snapshot. Explicit versioned re-audit may adopt a new policy. Detected sequence gaps and unverified configured prerequisites prevent a pass. Atomic writes bind each audit and its policy to the SHA-256 ledger. Evidence checks and state-isolation tests exercise the concurrency boundary.

## 6. Empirical Benchmarks & Performance Metrics

On Windows 11, Core i7-1360P and CPython 3.12.16, 100,000 core calls took 47.35 seconds at 2,112.1 calls/s and 0.345 ms P95. A separate 100,000-call SQLite run persisted all calls at 79.74 calls/s with 28.16 ms P95. Sustained local HTTP processed 2,000 calls at 77.6 calls/s with 120.81 ms P95 and no errors or timeouts. Deterministic fixtures yielded 36 true positives, 24 true negatives and three incomplete cases. The separately labeled semantic fixtures yielded six true positives, eight true negatives, one false positive and three false negatives (F1 0.75). These results describe synthetic fixtures.

## 7. Trade-Off Analysis & Scalability Limits

SQLite and a single process simplify offline evaluation but serialize writes. The optional operator key does not authorize users by tenant. Production evolution should use authenticated producer identities, tenant/call partitioned workloads, PostgreSQL persistence and independently anchored ledger checkpoints. This audit does not certify legal compliance. A commit cannot practically contain its own final hash because changing the file changes that hash. After creating the final commit, copy its full SHA from `git rev-parse HEAD` into the external submission record.

## 8. AI Assistance Audit Log

Codex generated implementation and verification artifacts. A local regression showed that integrity verification could pass when the current call projection was altered. The verifier now compares the projection against the latest hashed audit revision. Phase 2 also corrected an automatic policy-snapshot change on retry and review-row integrity coverage. The audit log preserves the dashboard aggregation defect and regression evidence.

