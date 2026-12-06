# VoiceGuard independent acceptance audit

This record preserves the earlier acceptance measurements. The [final hardening report](FINAL_ENGINEERING_HARDENING.md) covers the subsequent read-snapshot verifier, held-out corpus and signed HTTP workload.

**Verdict: CONDITIONAL.** VoiceGuard is a reusable, event-driven verifier for structured financial voice-agent evidence. It supports incremental ingestion and full per-call replay, with attributable findings and persistent revisions. The observed scope is a trusted local operator and synthetic or supplied events. Deployment at the average daily target is plausible from the measurements below. Production telephony integration, realistic peak demand, adversarial generalization and authenticated multi-tenant deployment remain unverified.

| Official criterion | Status | Internal score | Basis for deduction |
|---|---|---:|---|
| Correctness and System Invariants | PASS on tested structured cases | 28/35 | Evidence contract assumes complete instrumentation, deadline enforcement is replay-driven, natural-language signals miss paraphrases |
| Software Engineering Rigor and Maintainability | PASS for local build, storage and repeatable evaluation | 19/25 | Shared operator boundary, global SSE/job metadata, incomplete production identity and test coverage |
| Performance Optimization and Quantitative Depth | PASS for executed local workloads | 14/20 | Synthetic traffic and single-process SQLite. Missing production soak, realistic bursts, resource profiles and a 100k HTTP ingestion run |
| Technical Defense and Architectural Mastery | PASS for written defense | 16/20 | Actual evaluator defense, deployment assumptions and external trust remain unverified |
| **Total** | **CONDITIONAL** | **77/100** | Internal evidence-based assessment |

Status labels in this report describe executed checks. Section headings and analytical findings are not test results.

## Implementation inventory

| Area | Source and actual behavior | Maturity |
|---|---|---|
| HTTP ingestion | `src/voiceguard/main.py:create_app`, nested `ingest` and `producer_ingest`, with `io.py:parse_input, grouped`. JSON, JSON array, JSONL and batch endpoints validate typed payloads. A batch partitions into call streams | Implemented locally |
| Schema and verification | `domain.py:Event, Kind, PAYLOADS`; `engine.py:normalize, fingerprint, State, audit`. Replay orders by sequence, evaluates before transitions, tracks lifecycle, grants, pending actions and deadlines | Implemented for covered predicates |
| Policy | `policy.py:Policy, CompiledPolicy, load_policy, canonical, digest`; `policies/default.yaml`. YAML operator allowlist and event compatibility checks. `Store.ingest` pins ordinary replay, `Store.reaudit` explicitly adopts active policy | Implemented, fixed operator set |
| Semantic risk | `engine.py:SEMANTIC, semantic_matches`; `accuracy.py:score, evaluate`. Offline regex and Unicode normalization, with limited local negation handling. There is no external reasoning service | Heuristic baseline |
| Persistence and integrity | `store.py:Store.write, ingest, append, verify, get_call, call_events`. SQLAlchemy transactions, SQLite WAL and indexed projections with policy and revision linkage. Alembic migrations present | Implemented locally. PostgreSQL path unverified here |
| Jobs and simulation | `jobs.py:JobManager.start, command, run, process_call`, `simulation.py:Simulation, generate`. Two workload threads with cooperative cancellation and persisted status. Startup marks interrupted jobs failed | Implemented for local synthetic work |
| API access | `main.py:operator, tenant, require_call, require_finding`; `producer.py:authenticate, sign`. Selected-tenant filters for call and finding APIs. Optional shared operator key and tenant-scoped signed producer ingest | Local trust boundary. User-to-tenant authorization unsupported |
| Live updates | `main.py:stream`, `Store.stream_state`, `frontend/src/operations.tsx`. SSE polls current ledger/job state every 2 seconds and the client refreshes with REST | Local status stream, no durable delivery cursor |
| UI | `frontend/src/main.tsx:App, Calls, CallDetail, Policies, Workloads`; `overview.tsx:Dashboard`; `api.ts:useApi`. React, Router, Query, Vite and Recharts. Production app serves bundled assets and history fallback | Implemented, synthetic workspace |
| Benchmark and evaluation | `benchmark.py:benchmark`, `scripts/http_benchmark.py:exercise`, `scripts/evaluation.py:main`, `tests/`, `frontend/e2e/` | Reproducible local measurement |
| Packaging | `Dockerfile`, `compose.yaml`, `uv.lock`, `frontend/package-lock.json`, `README.md`, `SUBMISSION.md` | Image digests, locked uv and npm installs, loopback binding, /data volume |

## Safety model and invariant coverage

Let E equal the canonical sequence of validated events for one tenant, call and agent. Let S(0) be an empty NEW state and S(i+1) equal the replay transition of S(i) after event e(i+1). Most policy predicates inspect S(i) and the incoming event before its mutation. Evidence IDs and policy digest bind findings to the revision. This is executable runtime verification, with finite test evidence.

| ID | Predicate or guarantee | Evidence, severity and tested scope |
|---|---|---|
| 001 | Disclosure requires current subject-bound trusted system authentication. Auth expires at the exact cutoff | Critical, triggering disclosure. PASS for boundary and subject checks. Long-duration credential and omitted subject integration NOT TESTED |
| 002 | Disclosure, tool requests and commitments require current subject-bound consent. Revocation clears consent | High, triggering event. PASS for missing and revoked fixture cases |
| 003 | Structured disclosure and tool targets equal the event tenant | Critical, event target. PASS for default rule and selected-tenant query tests. Production user authorization NOT APPLICABLE |
| 004 | Requests use an allowed operation, active state, auth, consent and an unused action ID. Results match the pending request and trusted tool actor | High, request or result. PASS for mismatched and outstanding results and denied operations |
| 005 | Normalize repeated event identity to one logical effect. Reject conflicting identity or sequence | Structural. PASS for permutations, exact retries and concurrent duplicate fixture |
| 006 | Commitment consumes a matching subject-bound system offer with the same ID, currency and amount | Critical, triggering commitment. PASS for unapproved, mismatched-subject and repeated use fixtures |
| 007 | Active obligation closes only on timely trusted completion with matching ID. Deadline applies to both sequence distance and elapsed time | High, origin plus closure or overdue event. PASS for exact boundary, one-second-late and missing completion fixtures. Idle wall-clock alerts NOT APPLICABLE |
| 008 | Configured sensitive actions require ACTIVE lifecycle. A terminal call cannot restart | High, offending action. PASS for after-termination fixtures. Every possible event after termination NOT TESTED |
| 009 | Confirmed findings dominate incomplete evidence, heuristic review and PASS | PASS for independently specified conflicts and evaluator failure regression |
| 010 | Findings bind rule, policy, evidence and explanation to the revision | PASS for engine and rendered evidence-link tests |
| 011 | Replay state remains per call and storage serializes writers | PASS for tested concurrent retries and tenant-scoped lookups |
| 012 | Each revision has a policy digest. Ordinary arrivals pin the call policy | PASS for duplicate, late arrival and explicit re-audit cases |

Decision order is **VIOLATION > INCOMPLETE > REVIEW_REQUIRED > PASS**. Invalid payloads, rejected policies and conflicting events fail before a valid decision is emitted. The evaluator exception path records an issue so it cannot generate PASS by itself. A human review is a separate ledger action. Timestamp ties use sequence order. Time regressions and sequence gaps create uncertainty. Untrusted import assertions cannot establish privileged state. Explicit cross-tenant targets, operations outside the tool allowlist and actions after known termination can be conclusive even when other evidence is incomplete.

PASS means the covered checks found no issue in the received evidence. Detection of omissions without observable sequence gaps, mandatory disclosures with no configured predicate, trickier linguistic risks and wrong-but-authenticated upstream assertions remain outside that guarantee.

## Independent correctness and accuracy

- **PASS** · 18 new sequences across three seeds. IDs, timing, order and event counts vary. Every sequence carries an identical retry. All match independent outcomes. Unauthenticated structured disclosure with a heuristic finding remains VIOLATION. A heuristic with a sequence gap remains INCOMPLETE. Known benign complete calls pass.
- **PASS** · For the deterministic task, positive means a confirmed invariant violation. Across 12 non-abstaining sequences, TP 6, TN 6, FP 0, FN 0, precision/recall/F1 1.00. Six of 18 were INCOMPLETE (33.3%) and three were REVIEW_REQUIRED (16.7%). These are small designed checks. Existing synthetic fixture labels and their benchmark matches are separate evidence.
- **PASS** · Independent 12-example semantic measurement in `data/acceptance-semantic.json`. Positive means any heuristic risk tag. TP 4, TN 4, FP 2, FN 2. Precision, recall and F1 all 0.667, with six of 12 tagged. Approximate Wilson 95% interval for precision and recall is 0.30–0.90. These nonrandom examples are diagnostic.
- **FAIL** · Semantic generalization examples. Financial assurance TP/FN/FP = 1/1/1. Coercion TP/TN/FN = 1/1/1. Ambiguity TP/TN = 1/1. Benign phrase mention FP = 1. Unicode example TP = 1. Neutral boundary examples TN = 2. A paraphrased financial assurance and indirect coercion were missed, and one negated promise and one quoted mention raised review.
- **PASS** · Existing schema and producer regressions cover rejects for invalid input, trust boundary handling and signed evidence. The security review was defensive and relied on source inspection and the existing isolated test suite. Comprehensive live attack reproduction and authentication testing against a deployment are NOT TESTED.
- **NOT TESTED** · Real telephony payloads, production transcripts, independent accuracy on a representative customer distribution, sustained timestamp disorder, every supported policy permutation and all long-utterance cases.

## Durability, isolation and security

- **PASS** · Existing test suite rerun covers concurrent repeated ingestion, partial rollback including the transactional nonce, pinned late evidence, SQLite WAL reads during a held transaction, job pause/resume/cancel, startup recovery of committed calls and explicit re-audit. A paused or interrupted job is not a durable work queue. Ordinary delivery can be retried idempotently within the stored identity domain.
- **PASS** · Existing copied-database corruption regressions cover call projection, event content and projection, policy changes, review rows and chain duplication, reorder and deletion. Hashes are SHA-256 over canonical sorted compact JSON. Ledger entries link predecessor and body, with an independently stored local head. The chain is global, while normal audit list reads filter by tenant.
- **NOT TESTED** · Real database outage and retry timing, simultaneous authorized policy updates, multiple server processes, failure after job progress and call commit diverge, external anchoring and privileged rewrite detection. A complete local rewrite or tail truncation with a replaced head is outside the integrity guarantee.
- **P1** · User-to-tenant authorization is absent. Tenant-header scoping is a query convention and the optional operator key grants global operator access. Job listings and SSE snapshots are workspace-wide. Configured signed producers have distinct per-key tenant and event grants. Keep the loopback/local-operator deployment boundary.
- **P1** · Stream polling is bounded by stream slots but each connection polls the store. Integrity verification holds the writer lock while traversing records. No durable ingress queue is present.
- **P2** · Package manager lockfiles and digest-pinned images reproduced installation. Dependency advisory results are recorded separately below. Secrets and local databases are ignored by repository rules. This workspace has no verifiable Git metadata, so the tracked file list, secret scan of commit history and frozen SHA remain NOT TESTED.

## Frontend and end-to-end

- **PASS** · Fresh Chromium on Docker port 8000 rendered Overview, Live Monitoring, Call Explorer, Evidence Inspector, Violation Center, Policy Registry, Adversarial Lab, Simulation Studio, Benchmark Center, Audit Trail and System Settings. The overview total matched the API and the finding link opened its event.
- **PASS** · Six Playwright workflow/behavior tests on a separate local server and database. Coverage includes accepted/rejected imports, synthetic scenarios, policy feedback, evidence export, review persistence, dashboard historical/tenant filters, job controls and benchmark and integrity flows. Two optional screenshot suites were skipped.
- **PASS** · The finite Docker evaluation verified all ten imports and 24 simulation calls by expected decision, then verified 34 ledger entries. The runtime also completed these checks with Docker networking disabled.
- **NOT TESTED** · A single continuous live-volume browser workflow that mutates data and restarts the persistent deployment. The deployed data was preserved, and write workflows and recovery were exercised on isolated instances.

[Live overview](screenshots/final-ui/acceptance-overview-port-8000.png) · [Live evidence](screenshots/final-ui/acceptance-evidence-port-8000.png)

## Defects and submission blockers

| Severity | Finding | Disposition |
|---|---|---|
| P0 | Finite evaluation previously checked storage integrity only. A valid ledger with wrong call decisions still gave exit zero | Fixed in `scripts/evaluation.py`. Bundled import labels are external fixture metadata. Synthetic expectations are declared by scenario. The regression injects a wrong return value while actual writes continue and requires exit one |
| P1 | Policy documentation said current policy implicitly changes replay | Fixed documentation and confirmed existing pinning and re-audit tests |
| P1 | Semantic omissions and context-insensitive alerts demonstrated | Open local heuristic limitation. Retained review-only semantics and published labels and results |
| P1 | Tenant authorization and enterprise isolation unsupported | Open for production, explicitly outside local demonstration |
| P1 | Repository URL, roll identifier, candidate name and frozen SHA unverified | Submission blocker until supplied and verified. Resolve the document self-reference with the coordinator and submit the exact frozen SHA externally |

The AI assistance log documents the projection integrity and dashboard aggregation defects and their existing regression coverage. Model attribution was reduced to the verified tool name. The submission document is 567 whitespace-separated words including headers. No repository metadata was invented and no external changes were made.

## Performance measurements

**PASS** · Benchmarks used synthetic fixtures with seed 42 on a Windows 11 i7-1360P host with 16 logical processors and Python 3.12.16. HTTP ran against a disposable Docker Desktop Linux container with one Uvicorn process and SQLite. The seven HTTP measurements in the table predate the FastAPI and Starlette security update. Core and SQLite direct measurements used one worker on the host. Core wall time includes generation and scheduling, while per-call latency starts after generation. HTTP request latency includes response, and load generation precedes the measured run.

| Run | Calls | Producers | Calls/s | Wall s | P50 ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Core | 100,000 | 1 | 1,849.39 | 54.07 | 0.148 | 0.428 | 0.741 |
| SQLite direct | 10,000 | 1 | 126.08 | 79.32 | 6.45 | 15.45 | 24.01 |
| SQLite direct, extended run | 100,000 | 1 | 79.74 | 1,254.07 | 9.16 | 28.16 | 76.95 |
| HTTP one call/request | 120 | 1 | 43.90 | 2.73 | 22.18 | 34.61 | 41.80 |
| HTTP one call/request | 120 | 4 | 53.68 | 2.24 | 28.54 | 160.54 | 489.02 |
| HTTP one call/request | 120 | 8 | 67.51 | 1.78 | 45.12 | 274.44 | 697.65 |
| HTTP one call/request | 120 | 16 | 51.75 | 2.32 | 192.64 | 484.25 | 1,979.26 |
| HTTP one call/request | 120 | 32 | 62.76 | 1.91 | 331.67 | 822.95 | 1,767.57 |
| HTTP ten calls/request | 400 | 8 | 111.56 | 3.59 | 253.01 | 2,140.33 | 2,171.68 |
| HTTP one call/request, longer run | 1,500 | 8 | 66.68 | 22.50 | 47.47 | 220.69 | 1,605.52 |

Each HTTP run reconciled all calls via the persisted API count and retried one call at revision one. Across 2,500 calls there were zero reported HTTP errors or timeouts. The longer run saw 12,014 events, 534.03 events/s and simultaneous Call Explorer read P95 of 112.51 ms across 234 samples. At 32 producers, concurrent read P95 was 899.15 ms from eight samples. Representative one-call payloads averaged approximately 3 KB and eight events. The 10,000-call SQLite database held 74,613 unique events plus 10,000 rows each in calls, revisions and ledger. Its main database file was 124,362,752 bytes.

The average target is 1.157 calls/s. This traffic exceeded ten times that average, while the best measured HTTP burst of 111.56 calls/s fell short of 100 times it (115.74 calls/s). The rising latency with concurrency and lower throughput with persistence are measured. Serialized writes, full replay and ledger contention are mechanisms identified from the implementation. Their relative costs were not isolated. Batching increased measured throughput while raising whole-request P95. A 22.50-second run cannot establish a sustained operating ceiling or a full-day service objective.

**NOT TESTED** · 100,000 calls through HTTP intake, fixed arrival rate 1×/10×/100× and a long-duration soak, memory/CPU peaks, maximum latency, independent dashboard aggregation and SSE latency under load, injected disk slowdown and combined duplicate-heavy and long-transcript stress.

At 10× the stated daily call volume, benchmark write-lock wait and queue delay before changing architecture. If the single writer is limiting performance, add durable intake with per-tenant/call ordering, bounded idempotent workers and database/ledger partitions. Use dead-letter handling for persistent input failures and external anchors for independently verifiable audit checkpoints.

[Core raw results](../benchmarks/results/acceptance-core.json) · [SQLite raw results](../benchmarks/results/acceptance-persist.json) · [HTTP raw results](../benchmarks/results/acceptance-http.json)

## Problem 4 requirement matrix

| Requirement | Status | Evidence |
|---|---|---|
| Audit autonomous voice-agent activity with reusable rules | PASS | Structured event schema, versioned policy and independently labeled replay cases |
| Continuously receive events | PASS | Single-event and batch ingestion, stored revisions and streaming simulation regression |
| Detect violations and preserve supporting evidence | PASS | Structured detection, decision precedence, policy binding and browser evidence navigation |
| Preserve untrusted boundary and scoped producer evidence | PASS | Existing signed-request, revoked or absent prerequisite and subject checks in isolation |
| Operate an authenticated multi-tenant deployment | NOT APPLICABLE | Local operator and tenant-scoped producer boundary. User authorization is outside the current scope |
| Audit 100,000 daily calls through production-style intake | NOT TESTED | 100,000 core replays, 100,000 direct SQLite writes and finite concurrent HTTP workloads provide capacity evidence only |
| Generalize beyond known fixtures | PASS for the covered structured sample | Three unseen seeds. FAIL for two adversarial semantic paraphrases |
| Run a finite one-command evaluation | PASS | 34 individually checked calls, valid ledger and exit zero. Injected incorrect result returned exit one |
| Verify a published repository and frozen submission SHA | NOT TESTED | No Git metadata or submission URL supplied |

## Dependency and regression results

- **FAIL before remediation, PASS after** · npm audit listed three high-severity package findings across react-router, react-router-dom and zod. Pinned react-router-dom 7.18.7 and Zod 4.6.7. The production audit reported zero known findings after updating the lockfile.
- **FAIL before remediation, PASS after** · pip-audit reported 14 entries for Starlette 0.46.2, seven distinct advisory IDs. FastAPI 0.165.2 resolves to Starlette 1.10.0 in the updated uv lockfile. The final locked runtime scan reported no known vulnerabilities. These scans cover the package registries queried and exclude OS image packages.
- **PASS** · 73 pytest tests on the final Python lockfile, including 20 acceptance parameterizations and regressions. The framework emits a TestClient deprecation notice for its httpx compatibility path. Ruff passes.
- **PASS** · ESLint, 2 Vitest tests and TypeScript/Vite production build on the final frontend lockfile. The bundler reported nonfatal package-source annotation warnings from Zod. Five standard Playwright scenarios passed with both final lockfiles. Gate 1-specific history coverage was executed in the earlier six-scenario run and is also covered by the screenshot audit records.
- **PASS** · New restart regression imports a complete benign call, structured after-close disclosure and a gapped call. It closes and recreates the application on the same isolated SQLite database, retries all three, observes PASS/VIOLATION/INCOMPLETE with revision one, and verifies three ledger entries.

## Reproducible execution and deployed image

Use the documented finite command from the repository root.

~~~powershell
docker compose run --build --rm -e VOICEGUARD_DB=sqlite:////tmp/evaluation.db voiceguard python scripts/evaluation.py --check
~~~

**PASS** · The exact command took 4.16 seconds with build layers cached, including a 0.50-second sample run. The final uncached application build took 27.14 seconds. The build plus subsequent network-disabled evaluation took 30.29 seconds, including a 0.47-second sample run. The uncached build repeated Python and npm dependency installation. Its base image layers were already present and registry metadata resolved successfully. A first install with cold base images is NOT TESTED. Timing depends on network access during build and does not require internet at runtime.

**PASS** · The final Compose service uses FastAPI 0.165.2 and Starlette 1.10.0. Its restart preserved 34 calls and 256 events. Chromium on the final port 8000 image verified the HTML and linked JavaScript and CSS byte-for-byte against the workspace build, saw a connected SSE stream, reconciled dashboard counts and opened the evidence anchor. No browser page errors were reported.

The final-image HTTP spot check with eight producers persisted 400/400 calls at 63.30 calls/s, 505.49 events/s, P95 247.78 ms and P99 1,479.60 ms, with zero timeouts or errors. [Final spot-check raw output](../benchmarks/results/acceptance-http-final-spot.json)

**PASS** · A disposable container on the final image emitted SSE progress from 0 to 6 processed calls. Its job paused at 10, held that count while paused, resumed and completed all 24 intentionally unsafe synthetic calls with confirmed findings. A 40-call benchmark completed. The ledger had 58 valid entries before the HTTP spot check and 458 valid entries after that check and a Docker restart. Docker assigned a new loopback port on restart, so readiness and integrity were verified at the new port.

## Submission packaging follow-up

An isolated scratch Git index applied the workspace's ignore rules without initializing the workspace as a repository. At the time of the check, 169 files totaling 11.9 MB were eligible for staging. The list included SUBMISSION.md and excluded local databases, package caches, installed dependencies, virtual environments and browser binaries. A content scan configured to print paths only reported no matches for common private-key and token signatures in the checked files. This check covers the workspace snapshot. Commit history and the submitted repository remain unverified.

## Extended persistence verification

**PASS** · A fresh SQLite database completed 100,000 mixed synthetic calls with seed 42 and one benchmark worker. Wall time was 1,254.07 seconds, including fixture generation, for 79.74 calls/s. Reported per-call persistence P50/P95/P99 were 9.16/28.16/76.95 ms. Reopening SQLite read-only reconciled 100,000 call rows, 100,000 revisions, 100,000 ledger entries, 746,615 stored events, and one policy snapshot. The main database file occupied 1,247,838,208 bytes. All stored decision counts matched the benchmark output, and all fixture decisions matched their scenario labels. This benchmark uses the production engine through direct storage and does not exercise HTTP intake or prove production capacity over a full day.

The longer run was slower than the earlier 10,000-call run on the same host. These were separate runs, so the difference does not isolate database growth, disk contention or other environmental effects.

[Raw 100,000-call persistence benchmark](../benchmarks/results/acceptance-persist-100k.json)

**PASS** · The production integrity CLI reopened the completed database and returned valid for all 100,000 ledger entries. Verification took 532.98 seconds. This duration measures an offline audit in isolation. Since the current SQLite verifier holds a writer lock during traversal, a full check at this size warrants scheduled maintenance on a deployment that must continue accepting writes.
