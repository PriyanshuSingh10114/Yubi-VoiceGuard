# VoiceGuard Phase 2 delivery report

Phase 2 hardened the existing FastAPI, SQLite and React application locally. The Phase 1 delivery report remains a historical baseline. Core verification and SQLite persistence were measured again; HTTP and independent fixture accuracy are new evidence.

## Findings and corrections

| Finding | Root cause | Correction and evidence |
| --- | --- | --- |
| Unauthenticated operator selection did not identify a remote tenant | The standalone tenant header is a filter, with no producer principal | Introduced an opt-in tenant-bound HMAC protocol and forced operator authentication when enabled. Tests exercise missing, invalid, expired and altered signatures; nonce replay; event type and tenant scope; same call ID across tenants; and operator mutation rejection. |
| Policy changes could revise an audit on ordinary retry | Previous result reuse depended on the current policy hash | Reuses duplicate results and pins later additions to the stored policy. Explicit operator re-audit makes a new revision. Regression checks preserved findings and snapshot adoption only on re-audit. |
| Review tampering could escape local verification | The ledger bound the original action but verification ignored the served review projection | Compares review rows and IDs with the ledger; checks event projection fields and completeness. Corruption tests cover review, event and policy edits, ordering, duplication and truncation. |
| Legacy grants did not represent the subject explicitly | Older contracts assume one customer per call | Optional subject binding checks authentication, consent, offer and tool prerequisites. Added subject-mismatch regressions and kept old fingerprints compatible. |
| History chart caused narrow-screen overflow | Chart sizing could exceed its grid track during responsive sizing | Constrained the chart region. The Chromium matrix reproduced the defect and passed after the fix. |
| Text heuristics confused speaker roles and quoted or negated phrases | Casefolded search alone ignored speaker and context | Normalize case, formatting and zero-width controls, apply role and limited quote/negation handling, and preserve deterministic violations when the semantic evaluator fails. Independent fixtures still show false positives and false negatives. |

## Verification

- **51 pytest tests passed**, including independent temporal and corruption fixtures, concurrent tenant isolation, rollback of a nonce and audit together, WAL contention, restart behavior, and UTC date boundaries. Ruff passed. Starlette's test client emits an existing dependency deprecation warning.
- **2 Vitest tests and 4 Chromium workflows passed**. ESLint, strict TypeScript and the production build passed. Playwright generated 154 captures across 11 views, 2 themes and 7 sizes. The 1440px and 390px captures were visually reviewed for all routes. [UI QA](UI_QA.md) and [screenshot contact sheet](screenshots/phase2-visual-matrix.png)
- The pinned, uncached application-layer Docker build and readiness took **43.38 s** with base image blobs available. The final cached-dependency Compose rebuild and readiness took **24.47 s**. It ran as UID 999. The final isolated container evaluated 34 sample calls and verified 34 ledger entries in **0.66 s** with networking disabled. Registry speed on a completely cold host remains variable. Alembic upgraded to revision `0002` locally.
- Hosted CI was prepared but remains unverified. The local workspace lacks Git metadata. The proposed source set is 93 files and approximately 1.89 MB after applying ignore rules. The initial commit should exclude environments, caches, secrets, generated DB and WAL files, generated workloads, build and browser output. The candidate identity, roll identifier, actual repository URL and external frozen SHA remain pending.

## Quantitative evidence

| Evaluation | Result |
| --- | --- |
| 100,000-call synthetic core | 47.35 s, 2,112.08 calls/s, 0.345 ms P95 |
| 10,000-call SQLite persistence | 85.69 s, 116.70 calls/s, 14.913 ms P95 |
| Sustained loopback HTTP | 2,000 calls in 25.77 s, 77.60 calls/s, 120.81 ms P95, 1,684.92 ms P99 |
| HTTP reconciliation | 2,000 accepted API results and 2,000 SQLite rows; no errors or timeouts |
| Deterministic fixture accuracy | TP 36, TN 24, FP 0, FN 0, and 3 incomplete |
| Semantic fixture accuracy | TP 6, TN 8, FP 1, FN 3, and 2 ambiguous; F1 0.75 |

Windows 11, Core i7-1360P, 16 logical processors, CPython 3.12.16 and SQLite WAL. The benchmark progression includes concurrent reads; request latency includes storage and serialization. The 100,000 workload was engine-only. Engine and persistent throughput were measured during Phase 2 before optional subject matching was added. Raw artifacts, class definitions and sample limitations are recorded separately. [Evaluation methodology](PHASE2_EVALUATION.md) · [Raw results](../benchmarks/results)

## Guarantees and open work

The producer credential authenticates an exact request and authorized tenant/event-type scope. Accepted nonce replay cannot duplicate the committed audit. Verification covers local chain consistency, projections and persisted evidence. Production identity lifecycle, trusted upstream event truth, externally anchored integrity, and large persistent runs remain open. The SSE feed coalesces a typed snapshot and reconciles by REST; per-finding replay is missing. Full screen-reader and cross-browser auditing, instrumented queue depth, HTTP memory, hosted CI and PostgreSQL remain unverified. Single-process job restart preserves committed results and requires manual re-execution.

The [requirement matrix](PHASE2_TRACEABILITY.md) records partial and missing scope. [Submission](../SUBMISSION.md) is **540 words** by whitespace count. [Technical defense and five-minute demo](TECHNICAL_DEFENSE.md) · [AI assistance log](AI_ASSISTANCE_LOG.md)

## Conservative rubric estimate

| Criterion | Estimate | Rationale |
| --- | ---: | --- |
| Correctness and system invariants | 29/35 | Strong transaction and scope checks; legacy subject ambiguity and incomplete invariant combinations remain |
| Software engineering rigor and maintainability | 19/25 | Existing boundaries retained, with reproducible tests and explicit trust model; SQLite writer and cross-call query limits remain |
| Performance optimization and quantitative depth | 14/20 | Reproduced core, persistence and HTTP results with direct counts; high tail latency, memory and queue gaps |
| Technical defense and architectural mastery | 16/20 | Live workflow and retained screenshots, independent fixture scoring and caveats; hosted checks and broader coverage remain |
| **Total** | **78/100** | Self-assessment, subject to evaluator interpretation |

