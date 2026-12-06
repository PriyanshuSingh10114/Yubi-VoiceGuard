# Final competitive engineering hardening

## Acceptance status

**CONDITIONAL.** The local structured-event and transcript demonstration remains reproducible. Idle temporal expiry still depends on replay. Submission identity and the externally submitted frozen SHA require confirmation. The prototype is a single trusted-operator deployment with optional signed, tenant-scoped producers.

| Requirement | Evidence |
|---|---|
| Required repository files and eight submission sections | Present. Candidate metadata and repository confirmation remain pending |
| Pinned dependencies and Docker build | uv lock, npm lock and digest-pinned base images |
| Finite evaluation within three minutes | Timed in Docker below, including expected decision comparison and ledger verification |
| Automated invariant and replay tests | 78 backend tests passed. Policy, provenance, sequence, retry, late evidence, and stored state verified |
| Idle deadline monitor | Open calls with unresolved escalation evidence remain incomplete. No independent live expiry mechanism is enabled |
| Evaluation at scale | Core, SQLite and the post-fix signed HTTP run each completed 100,000 synthetic calls. A full-day production-shaped soak remains unverified |
| Technical defense and AI assistance audit | Available with source references and previously reproduced defects. Hosted CI was not executed from this workspace |

## Temporal verification

The implementation in `src/voiceguard/engine.py:audit` uses event sequence distance and elapsed event time. A trusted completion before or exactly on the configured escalation boundary can satisfy the obligation. The regression covers one second before, exactly at, and one second after. At the first later event or closure, an unmet obligation becomes a confirmed violation when evidence is sufficiently complete. An idle open call remains incomplete. A late-arriving completion whose event time was within the boundary creates a later valid revision when it fills the missing sequence slot. A retry preserves that revision.

The new regressions in `tests/test_temporal.py` cover the idle historical case without applying current wall time and late-arriving timely completion with two valid ledger revisions. Existing tests cover deadline inclusion and one second late. Signed request freshness does not prove an event is live. Scheduling historical event timestamps against wall time could create false alerts. A safe extension needs explicit opt-in live provenance and clock semantics, a durable indexed pending-obligation table, a transactional race check, and immutable observations that can be superseded on late evidence. Scheduler expiry, concurrent resolution, and scheduler restart are untested because the scheduler is absent.

## Ledger concurrency

`src/voiceguard/store.py:Store.verify` previously entered the same SQLite BEGIN IMMEDIATE transaction used for ingestion. It now explicitly begins a deferred SQLite read transaction under WAL before the first SELECT. The first read establishes one snapshot for the whole verification. SQLite can still accept concurrent commits. PostgreSQL requests repeatable read, which was not exercised. The verifier fetches referenced events in bounded batches of 256 indexed tenant/event IDs. Chain, head, count, canonical digest and projection checks remain in place.

The regression in `tests/test_phase2.py` pauses verification after the SQL ledger read, commits a second call concurrently, then verifies the original one-entry snapshot. A later check sees both entries. Existing copied-database corruption tests still pass. A long-running reader can delay WAL checkpointing, and the verification result covers the snapshot boundary.

## Held-out semantic challenge

The baseline evaluator was frozen for the 100 newly authored synthetic utterances. Earlier files remain separate development and comparison sets. Positive prediction means any heuristic flag. Results were TP 16, TN 31, FP 9 and FN 44, with precision 0.640, recall 0.267 and F1 0.376. The challenge set emphasizes paraphrase and ambiguous context, so the numbers do not estimate production prevalence or field accuracy. The deterministic verifier remains authoritative.

[Held-out labels](../data/hardening-semantic-heldout.json) · [Case-level scores](../benchmarks/results/hardening-semantic-heldout.json)

```powershell
uv run --locked python scripts/semantic_heldout.py
docker compose run --build --rm -e VOICEGUARD_DB=sqlite:////tmp/evaluation.db voiceguard python scripts/evaluation.py --check
```

## Deployment and demonstration

The flagship call remains synthetic. Use Overview to open the worked investigation. Show authenticated and consented state, replay the revocation, inspect the exact disclosure and separate assurance warning, then open the overdue escalation at call closure. The signed HTTP workload uses a separate container and two authenticated tenant-scoped keys. The UI remains a trusted local-operator console. There is no telephony or audio integration, distributed recovery, external ledger anchor, or per-user tenant authorization. Committed records survive restart and interrupted jobs are marked failed.

## Reproducibility checks

On the final writer fix, the exact documented Compose command took 5.59 seconds with cached layers. An uncached application build took 39.32 seconds, and build plus the subsequent network-disabled sample evaluation took 43.20 seconds. Base image layers were already present. Both modes checked 34 expected decisions and verified all 34 sample ledger entries. The benchmark and build overlapped on the local host. GitHub Actions config covers locked installs, backend and frontend tests, linters, the TypeScript/Vite build, migration, browser smoke and Docker evaluation. Hosted CI was not run from this workspace.

## Signed workload procedure

Start a disposable image on a distinct loopback port with no demonstration volume. Configure producer IDs bench-a and bench-b with distinct ephemeral fixture secrets, each bound to its corresponding tenant. Grant CALL_STARTED, AUTHENTICATION_SUCCEEDED, AUTHENTICATION_FAILED, CONSENT_GRANTED, SENSITIVE_DATA_DISCLOSED and CALL_ENDED. Supply the same producer config and operator credential to the host driver. The producer API and nonce handling are described in the producer protocol.

~~~powershell
uv run --locked python scripts/signed_http_benchmark.py --url http://127.0.0.1:<disposable-port> --calls 100000 --concurrency 8 --output benchmarks/results/hardening-signed-http.json
~~~

The driver uses independent expected labels for complete calls, absent authorization, missing evidence and shuffled delivery. It also submits an exact retry and a conflicting identity per 100 primary calls. It measures signed-request round trips, queries the call list during ingestion, and reconciles expected counts against returned tenant summaries. The container is disposable, so the 100,000-call synthetic workload is separate from the local demonstration ledger. [Producer protocol](PRODUCER_PROTOCOL.md)

## Ledger timing and regression results

On the same 100,000-entry acceptance database, the prior verifier took 532.98 seconds and the hardened verifier returned valid for every entry in 284.59 seconds. That was 46.6% shorter in this repeat. The runs used separate host conditions, including concurrent signed HTTP benchmarking during the repeat, so the timing does not isolate the contribution of batch reads.

Final checks passed 78 pytest tests, 2 Vitest tests, Ruff, ESLint, TypeScript/Vite and six standard Playwright workflows. Three optional screenshot scenarios were skipped. A fresh Chromium run on the hardened port-8000 container matched its HTML, JavaScript and CSS to the local build, opened the exact flagship disclosure, and verified the preserved 218-entry ledger.

## Sustained signed HTTP run

The 100,000-primary-call attempt finished in 1,066.50 seconds. Eight concurrent producers shared two separately scoped tenant keys and a single Uvicorn process. There were 102,000 HTTP requests including 1,000 retries and 1,000 intentionally conflicting deliveries.

| Result | Measured |
|---|---:|
| Primary calls submitted | 100,000 |
| Primary calls accepted and uniquely persisted | 99,968 |
| Unexpected primary failures | 32 (16 HTTP 500 and 16 remote protocol errors) |
| Expected identity conflicts | 1,000 HTTP 409 responses |
| Identical retries | 1,000 HTTP 200 responses, no additional call revisions |
| Accepted unique events | 479,847 |
| Accepted calls per second | 93.73 |
| Request P50 / P95 / P99 | 37.53 / 158.09 / 1,323.07 ms |
| Concurrent read samples / P95 | 3,642 / 90.92 ms |
| Client timeouts | 0 |
| SQLite main database bytes after run | 819,122,176 |

Direct SQLite counts agreed with API totals. The tenant counts were 49,986 and 49,982. All 99,968 accepted outcomes matched their independently specified fixture expectation. In-flight Docker samples were 105.35%, 105.67% and 80.11% CPU, with 95.58, 133.7 and 163.1 MiB memory, respectively. These were point samples. After ingestion and the ending aggregate queries, the container reported 367.1 MiB. The run exits nonzero if any primary request fails. This is a 100,000-call attempt with partial acceptance, and cannot establish full-day production capacity or zero loss at the requested volume.

[100,000-call signed HTTP artifact](../benchmarks/results/hardening-signed-http.json)

## HTTP failure diagnosis and correction

A separate 20,000-call repeat reproduced five primary failures. Server logs identified SQLite's BEGIN IMMEDIATE returning database is locked after the busy wait. This provides a reproduced failure mechanism. The earlier container's logs were unavailable, so individual errors from the 100,000-call attempt cannot all be assigned that cause.

The SQLite store now waits on a bounded in-process writer lock before checking out a database connection. SQLite still enforces the database writer lock for other processes. A local queue timeout or SQLite busy response at transaction start becomes HTTP 503 with Retry-After. The regression holds a separate SQLite writer transaction, verifies the API response and retries the same signed envelope after the lock is released. The retry commits at revision one, which confirms the busy attempt did not consume its nonce.

[Pre-fix diagnostic run](../benchmarks/results/hardening-signed-http-diagnostic.json)

## Post-fix signed HTTP repeat

**PASS.** The same eight-producer, two-tenant workload completed 100,000 of 100,000 primary calls. All 480,000 unique events and all decisions reconciled with API and SQL counts. Each tenant persisted 30,000 passes, 10,000 violations, and 10,000 incomplete calls. No unexpected failures or timeouts occurred. The 1,000 idempotent retries preserved revision one, and the 1,000 conflicting deliveries returned the expected HTTP 409.

| Metric | Before | After |
|---|---:|---:|
| Accepted primary calls | 99,968 | 100,000 |
| Unexpected failures | 32 | 0 |
| Wall seconds | 1,066.50 | 1,147.17 |
| Accepted calls/s | 93.73 | 87.17 |
| HTTP request P50 / P95 / P99, ms | 37.53 / 158.09 / 1,323.07 | 74.50 / 155.63 / 360.86 |
| Concurrent read P95, ms | 90.92 | 150.26 |
| Concurrent read samples | 3,642 | 3,993 |
| Main database bytes | 819,122,176 | 820,736,000 |

The post-fix point samples recorded CPU at 108.85% and 106.84%, memory at 123.8 and 154.9 MiB, and main-database size at 375,246,848 and 624,250,880 bytes. The termination sample after ending queries reported 368.1 MiB. The repeat exchanged some throughput and median latency for a substantially lower measured request tail and no unexpected failures. Testing conditions varied, so the measurements do not isolate the effect of the mutex.

[Post-fix raw signed HTTP repeat](../benchmarks/results/hardening-signed-http-serialized.json)

## Final submission checks

The required files are present, GitHub Actions is configured, and SUBMISSION.md has all eight mandatory sections and is 582 words, below the 800-word limit. Confirm the candidate details and repository, then record the full SHA externally for the final published commit. Hosted CI has not been verified. No commits were pushed during hardening.
