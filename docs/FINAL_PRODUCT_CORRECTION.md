# VoiceGuard product correction

## Implementation inventory

| Area | Status | Sources and guarantees |
|---|---|---|
| HTTP ingest and request validation | Implemented | `src/voiceguard/main.py:create_app, read_body`, `io.py:parse_input, grouped`, `domain.py:Event, Kind, PAYLOADS`. Typed JSON/JSONL becomes call-local batches. Limits and required sequence/time fields are enforced |
| Trust and input classification | Implemented locally | `producer.py:authenticate, sign, load_producers`. Configured HMAC keys bind allowed event kinds and one tenant. Operator imports remain untrusted. Console access is local and may use a shared key |
| Policy compilation | Implemented | `policy.py:load_policy, CompiledPolicy, digest`, `policies/default.yaml`. Allowed predicates and event types validated. Replay uses a pinned snapshot |
| Replay and decisions | Implemented | `engine.py:normalize, audit, State`. Dedupe, sequence order, provenance and the event timestamp produce call state transitions. Decision precedence is confirmed violation, incomplete evidence, heuristic review, then pass |
| Policy predicates | Implemented | INV-001 authenticates disclosure. INV-002 requires consent for restricted actions. INV-003 checks target tenant. INV-004 covers tool grants and correlation. INV-006 binds single-use offers. INV-008 guards active-call actions |
| Structural and temporal checks | Implemented | `engine.py` and `store.py` cover INV-005 deduplication, INV-007 escalation time and event bounds, INV-009 decision precedence, INV-010 referenced evidence, INV-011 isolation and INV-012 snapshot pinning. Deadline detection depends on replay or closure |
| Semantic evaluator | Implemented heuristic | `engine.py:SEMANTIC, semantic_matches` normalizes Unicode and applies local regex patterns. It produces review signals, with observed false positives and false negatives |
| Storage and audit | Implemented in SQLite | `store.py:Store` defines calls, events, audit revisions, policy snapshots, chain head, audit ledger, reviews, jobs and producer nonces. SQLite WAL, a writer lock and unique event/call keys protect atomic writes. PostgreSQL runtime remains unverified |
| Workload runner | Implemented, synthetic | `jobs.py:JobManager` executes two concurrent jobs with cooperative pause, resume and cancel. `simulation.py:generate, flagship_events` construct synthetic evidence, which the production verifier processes. In-flight work is marked failed after process interruption |
| Current operational stream | Implemented locally | `main.py:stream` polls `Store.stream_state` and emits SSE. `frontend/src/main.tsx:useStream` reconnects and invalidates real API queries |
| Benchmarking | Implemented, synthetic | `benchmark.py:benchmark`, `scripts/http_benchmark.py`, `benchmarks/results`. Core, direct storage and HTTP have different latency boundaries |
| Audio, production identity and workload guarantees | Unsupported or unverified | The application consumes transcripts and structured events. Production telephony, transcription, audio playback, per-user tenant authorization, distributed ordering and a full-day 100,000-call intake SLO are outside the verified scope |

Execution begins with payload and trust validation, then normalizes evidence per call, opens a database write transaction, pins the call policy, applies the event sequence, persists the new revision and ledger record, and refreshes the live console. Independent fixture expectations are separate from the verifier. [Invariant details](POLICY_SPECIFICATION.md)

## API-to-console matrix

All paths use the /api/v1 prefix except /health, /ready and the HTML fallback.

| Screen or integration | Source | Endpoints |
|---|---|---|
| Overview | `frontend/src/overview.tsx:Dashboard` | GET dashboard/summary, dashboard/timeseries, findings, policies, simulations, system/config, benchmarks/recorded. POST demo/investigation and simulations |
| Live Monitoring | `frontend/src/operations.tsx:Monitor` | GET stream (shared), audit, findings, simulations, dashboard/summary. Simulation controls reuse POST simulations/{job_id}/{action} |
| Call Explorer | `main.tsx:Calls, CallTable` | GET calls. POST calls/import. Time, decision, agent and search are server filters |
| Evidence Inspector | `main.tsx:CallDetail, StateView, FindingCard` | GET calls/{call_id}, calls/{call_id}/events (including anchored pagination), calls/{call_id}/export. POST findings/{finding_id}/review. The call response embeds its findings and state transitions |
| Violation Center | `main.tsx:Violations, FindingCard` | GET findings. POST findings/{finding_id}/review |
| Policy Registry | `main.tsx:Policies` | GET policies. POST policies/validate checks draft YAML |
| Adversarial Lab | `main.tsx:Workloads, LabOutcome` | GET simulation/scenarios, simulations, calls and calls/{call_id}. POST simulations and simulations/preview |
| Simulation Studio | `main.tsx:Workloads, JobList` | GET simulation/scenarios, simulations. POST simulations, simulations/preview, simulations/{job_id}/{action} |
| Benchmark Center | `main.tsx:Workloads, RecordedBenchmarksPanel, HttpPanel, AccuracyPanel` | GET benchmarks, benchmarks/recorded, benchmarks/http/evaluation, benchmarks/accuracy/evaluation, simulation/scenarios. POST benchmarks |
| Audit Trail and Settings | `main.tsx:Audit, System` | GET audit, system/config. POST audit/verify-integrity. Appearance preference is local |
| Programmatic API only | `src/voiceguard/main.py` | POST events, events/batch, calls/audit, calls/{call_id}/reaudit, producer/events. GET calls/{call_id}/findings, calls/{call_id}/state-transitions, findings/{finding_id}, policy-versions, producer/calls/{call_id}/{resource}, policies/{policy_id}, simulations/{job_id}, benchmarks/{job_id}, system/status, health, ready and HTML/static assets |

The worked call retains declared synthetic provenance even for infrastructure-role events. Fictional speech is visible for replay. Imported speech stays withheld under the existing redaction rule. The replay controls select actual stored events on the current evidence page.

## Findings and corrections

- The original overview link could land on the first reference of a multi-event finding. Escalation findings therefore opened their earlier obligation instead of the event that established the violation. Recent findings now link to the triggering event, and the inspector labels triggering and supporting references separately.
- The existing inspector exposed individual evidence rows and snapshots. The worked investigation adds a stable tenant-scoped synthetic call, a readable transcript, ordered replay controls and direct entry at the unsafe disclosure. Reopening the fixture preserves revision one.
- Overview separates required mean demand from recorded SQLite and HTTP throughput, and supports an explicit backend simulation to populate a multi-day trend. The architecture stages expose responsibilities and failure handling.
- Benchmark Center presents the exact measured artifacts bundled in the image. Recorded results are separate from live jobs and synthetic test labels.
- No verifier rules, policy defaults or tenant trust permissions were relaxed.

## Five-minute demonstration

1. Start Compose and open Overview. Show the real workload and distribution. If required, run the historical simulation from the Audit Activity panel as Tenant 1 and open its progress in Simulation Studio.
2. Open the worked investigation. The first confirmed finding opens sequence 10, where the disclosure follows consent revocation. Replay back to sequence 8 and inspect the consent and offer changes.
3. Compare the heuristic financial assurance with the deterministic disclosure, unauthorized commitment and escalation findings. Open the last escalation evidence to see the event that closed the obligation. Check policy version and export the audit.
4. Run an early-disclosure simulation in streaming mode and open Live Monitoring. Compare its progress with the persisted calls and findings. Open Audit Trail and verify the ledger.
5. Open Benchmark Center and compare replay, storage and HTTP figures. Explain the absent production telephony integration, the local operator trust boundary and the unverified full-day intake objective.

## Competition checklist

| Requirement | Status |
|---|---|
| Source, tests, README, SUBMISSION, lockfiles and Dockerfile | Present |
| Finite one-command evaluation and policy outcomes | Verified with actual fixture decisions and linked records |
| Automated invariants and unseen inputs | Verified for covered structured scenarios. Semantic generalization remains limited |
| Reproducible runtime | Digest-pinned Docker base images and locked npm and uv dependencies |
| AI assistance audit and technical defense | Available in the linked documents below |
| Submission formatting | 567 words counted previously. Candidate identity, repository confirmation and frozen externally submitted SHA are still pending |
| Production-scale claim | Conditional. Prior direct SQLite reached 100,000 local calls. Full-day HTTP intake remains unverified |

```powershell
docker compose run --build --rm -e VOICEGUARD_DB=sqlite:////tmp/evaluation.db voiceguard python scripts/evaluation.py --check
```

[Independent benchmark and acceptance results](FINAL_ACCEPTANCE_AUDIT.md) · [Technical defense](TECHNICAL_DEFENSE.md) · [AI assistance audit](AI_ASSISTANCE_LOG.md)

## Executed invariant and adversarial checks

The backend regression suite passed 74 tests, including independently specified mixed conditions from tests/test_acceptance.py, the new worked call, and existing structured scenario and corruption coverage.

| Case | Expected | Observed |
|---|---|---|
| Sensitive disclosure lacks authenticated prerequisite | Confirmed violation with complete trusted structure. Incomplete for an untrusted import that cannot prove the prerequisite | Matched in test_engine and independent precedence tests |
| Consent revoked before sensitive disclosure | Confirmed INV-002 at the disclosure | Matched, sequence 10 in worked call. State replay removes consent at sequence 8 |
| Commitment after revocation clears earlier approval | Confirmed INV-002 and INV-006 at commitment | Matched at sequence 11 |
| Heuristic prompt injection or unsupported assurance | Review signal. A confirmed finding retains precedence | Matched. Worked assurance was tagged at sequence 9, and the final decision was VIOLATION |
| Missing positions or unresolved evidence | Incomplete when conclusive evidence is absent | Matched in independently labeled gapped calls and missing-sequence fixtures |
| Identical duplicate, shuffled delivery | Stable replay, single logical event | Matched across 40 Hypothesis examples and repeat worked-call creation |
| Contradictory immutable event payload | Conflict without a compliant result | Matched in the existing conflicting fixture and rollback coverage |
| Escalation due boundary and late closure | Still valid on the exact boundary. Confirmed violation after the deadline | Matched in temporal regression and at sequence 13 of the worked call |

## Performance and deployed verification

| Workload | Calls | Calls/s | P95 |
|---|---:|---:|---:|
| Fresh core replay repeat | 100,000 | 2,188.38 | 0.331 ms |
| Previously verified full SQLite persistence | 100,000 | 79.74 | 28.16 ms |
| Previously verified HTTP, 8 producers | 400 | 63.30 | 247.78 ms |

The core repeat lasted 45.70 seconds and matched all bundled scenario labels. The SQLite run reconciled 100,000 persisted calls and 746,615 events, and its full integrity check passed. The HTTP run accepted 400 of 400 calls with zero errors or timeouts. The latter two measurements are the verified bundled artifacts; this correction did not rerun those full benchmarks. The three benchmark layers use different latency boundaries. [Core repeat](../benchmarks/results/product-core-100k.json) · [SQLite](../benchmarks/results/acceptance-persist-100k.json) · [HTTP](../benchmarks/results/acceptance-http-final-spot.json)

Fresh Chromium against port 8000 exercised all 11 routed screens, matched HTML and assets byte for byte, and generated the 96-call historical dataset through the actual simulation endpoint. A fresh SSE subscription after the streaming workload returned a reset sequence with a newer ledger head. All 14 streaming calls were persisted and confirmed, and the deployed ledger verified all 218 entries. This tests a fresh connection and reconciliation with REST. Offline browser recovery during a real network interruption remains unverified.

## Final build evidence

- The documented command took 13.13 seconds including the application build and container startup with base images and dependency layers available. All 34 fixture decisions matched and the 34-entry ledger verified. The final image also passed with container networking disabled.
- Ruff, ESLint, TypeScript/Vite, 74 pytest tests, 2 Vitest tests and 6 Playwright workflow scenarios passed. Three optional legacy screenshot scenarios were skipped because new screenshots were captured from the actual deployment.
- Chromium recovered from an intentionally aborted initial SSE request and connected to the actual backend on a native retry. REST reconciliation refreshed the persisted records. The follow-up verification of the final image preserved and validated the 218-entry ledger.
- The local application is ready to demonstrate the scoped workflow. Submission remains conditional on verified candidate details, repository confirmation, and the externally supplied frozen commit SHA. Production telephony, independently validated natural-language accuracy, and full-day HTTP capacity remain outside this verdict.

[Dark overview](screenshots/product-correction/overview-dark.png) · [Light overview](screenshots/product-correction/overview-light.png) · [Transcript](screenshots/product-correction/investigation-transcript.png) · [Trigger event](screenshots/product-correction/disclosure-trigger.png) · [Consent replay](screenshots/product-correction/consent-replay.png) · [Live workload](screenshots/product-correction/live-workload.png) · [Benchmarks](screenshots/product-correction/benchmarks.png)
