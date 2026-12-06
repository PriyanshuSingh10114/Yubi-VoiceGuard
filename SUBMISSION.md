<div align="center">

# VoiceGuard — Challenge Submission

**Submission Header:** Problem 4 — AI Voice Agent Safety & Invariant Verification

[![Problem 4](https://img.shields.io/badge/Challenge-Problem_4-4f46e5.svg?style=for-the-badge)](README.md)
[![Candidate](https://img.shields.io/badge/Candidate-Priyanshu_Singh-1e293b.svg?style=for-the-badge)](https://github.com/PriyanshuSingh10114)
[![Institution](https://img.shields.io/badge/VIT_Bhopal-23BCY10114-0f766e.svg?style=for-the-badge)](https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard)
[![Repo](https://img.shields.io/badge/GitHub-Yubi--VoiceGuard-181717.svg?style=for-the-badge&logo=github&logoColor=white)](https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard)

</div>

| Field | Details |
| :--- | :--- |
| **Candidate Name** | Priyanshu Singh |
| **Institution & Roll Identifier** | VIT Bhopal University \| 23BCY10114 |
| **GitHub Repository Link** | https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard |
| **Target Commit Hash** | `[Provide externally after freezing the submission commit]` |

---

## 1. Problem Definition

Financial voice agents need continuous, evidence-backed auditing at a target of 100,000 calls/day. Conversation claims alone cannot establish customer identity, consent or authority to commit funds.

---

## 2. Solution Approach with Use Case

VoiceGuard replays structured call evidence against a compiled YAML policy. In a complete trusted stream, a balance disclosure before authentication produces a confirmed finding that points to the disclosure. An uploaded authentication declaration cannot grant authorization. A sequence gap produces incomplete evidence unless the verifier has enough evidence to establish a violation.

---

## 3. User Interface Design

The operations console exposes persisted decisions, simulation jobs, policy rules, findings, benchmark runs and an evidence timeline. Operators can filter records and record review actions without altering the original finding.

---

## 4. System Architecture & Technical Approach

FastAPI accepts versioned events. An optional HMAC producer protocol binds requests to a tenant and event-type grants, with transactional nonce replay protection. Python replay allocates call-local state and resolves prerequisite checks in canonical order. SQLite WAL stores evidence, policy snapshots and audit revisions in transactions. React loads persisted data through REST and receives refresh notifications through SSE. The offline semantic baseline requests review for heuristic text signals.

---

## 5. Invariants, Concurrency & Edge Conditions

Tenant-scoped identities and unique sequence slots reject conflicting retries. Duplicate delivery produces no duplicate logical event. Reordering triggers full replay under the call's pinned snapshot. Explicit versioned re-audit may adopt a new policy. Detected sequence gaps and unverified configured prerequisites prevent a pass. Atomic writes bind each audit and its policy to the SHA-256 ledger. Read-snapshot tests verify that SQLite ingestion can commit during ledger verification. Idle escalation deadlines remain replay-driven.

---

## 6. Empirical Benchmarks & Performance Metrics

On Windows 11, Core i7-1360P and CPython 3.12.16, 100,000 core calls took 45.70 seconds at 2,188.38 calls/s and 0.331 ms P95. A separate 100,000-call SQLite run persisted all calls at 79.74 calls/s with 28.16 ms P95. After fixing SQLite writer contention, a 100,000-call signed HTTP repeat persisted every call at 87.17 calls/s with 155.63 ms request P95 and zero unexpected failures. Deterministic fixtures yielded 36 true positives, 24 true negatives and three incomplete cases. A separate 100-case semantic challenge set yielded 16 true positives, 31 true negatives, nine false positives and 44 false negatives (F1 0.38). These results describe synthetic fixtures.

---

## 7. Trade-Off Analysis & Scalability Limits

SQLite and a single process simplify offline evaluation but serialize writes. The optional operator key does not authorize users by tenant. Production evolution should use authenticated producer identities, tenant/call partitioned workloads, PostgreSQL persistence and independently anchored ledger checkpoints. This audit does not certify legal compliance. A commit cannot practically contain its own final hash because changing the file changes that hash. After creating the final commit, copy its full SHA from `git rev-parse HEAD` into the external submission record.

---

## 8. AI Assistance Audit Log

Codex generated implementation and verification artifacts. A local regression showed that integrity verification could pass when the current call projection was altered. The verifier now compares the projection against the latest hashed audit revision. Phase 2 also corrected an automatic policy-snapshot change on retry and review-row integrity coverage. The audit log preserves the dashboard aggregation defect and regression evidence.
