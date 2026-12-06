# Requirement traceability

Status reports behavior exercised in Phase 2. Requirements with multiple acceptance conditions are split where they have different outcomes.

| Prior brief | Requirement | Status | Implementation and evidence |
| --- | --- | --- | --- |
| 1–4 | Offline audit layer, sample evidence, reproducible workflow | Implemented and verified | CLI, `scripts/evaluation.py`, Docker smoke, delivery report |
| 5–6 | Python/FastAPI/SQLAlchemy/Alembic, React/TypeScript/Tailwind/Query/Table, strict lockfiles | Implemented and verified | `pyproject.toml`, `migrations/`, frontend lock, native and container builds |
| 5 | PostgreSQL production use | Explicitly outside standalone evaluation scope | SQLite tested; PostgreSQL dialect paths unverified |
| 7 | Typed bounded events, operator ingestion and JSONL | Implemented and verified | `domain.py`, `io.py`, sample schema, pytest and browser import |
| 8, 35 | Trust boundary, signed ingestion, scoped access | Implemented and verified | `producer.py`, producer route, `tests/test_producer.py` |
| 8, 35 | Production identity lifecycle, external secret storage, quotas | Explicitly outside standalone evaluation scope | Local key protocol and operator model documented |
| 9, 26 | Configurable YAML, state predicates, inspect and validate | Implemented and verified | `policy.py`, `policies/default.yaml`, Policy Registry workflow |
| 10 | Authentication, consent, tenant targets, tools, offer checks, escalation, terminal checks | Implemented and verified | `engine.py`, temporal tests and signed fixture tests |
| 10 | Authorization across customer subjects | Partially implemented | Optional pseudonymous subject binding is verified; legacy subject-free calls assume continuity |
| 10–11 | Canonical order, duplicates, reordering, concurrent and tenant state isolation | Implemented and verified | `store.py:ingest`, Hypothesis permutation/duplicate, producer concurrency, WAL test |
| 10–11 | Explicit re-audit, old result retention, stable snapshot across arrivals | Implemented and verified | `store.py:reaudit`, `test_pinned_policy_duplicate_late_and_explicit_reaudit` |
| 10 | Every invariant's full positive/negative/boundary/adversarial cross-product | Partially implemented | Policy matrix, independent Phase 2 cases and temporal tests; combinations remain |
| 12–13 | Independent deterministic and heuristic decisions, incomplete evidence, evidence references | Implemented and verified | `engine.py`, accuracy artifacts, semantic-failure and provenance tests |
| 12 | Context-aware semantic understanding or calibrated probability | Explicitly outside standalone evaluation scope | Offline heuristic measured separately; failure cases disclosed |
| 14, 31 | Hash-chain checks, evidence projection, policy record and review consistency | Implemented and verified | `Store.verify`, review/edit/duplicate/reorder/truncate tests, browser ledger check |
| 14 | External anchors and sole-administrator full-chain rewrite detection | Explicitly outside standalone evaluation scope | Local chain verification against local head |
| 15 | Seeded varied scenario generation, duplicate and out-of-order arrival | Implemented and verified | `simulation.py`, held-out seeds, fixture ground truth and scenario tests |
| 15 | Configurable call length and arbitrary scenario distribution | Partially implemented | Seeded variation and scenario/violation weights; no arbitrary mixture editor |
| 16 | Start, pause, resume, cancel, refresh, restart | Implemented and verified | `jobs.py`, job tests and Chromium workflow |
| 16 | Transparent process recovery | Partially implemented | Interrupted jobs marked failed, committed calls retained; no durable resume or worker lease |
| 17 | Readiness, read/write API, scopes, pagination, export and OpenAPI | Implemented and verified | `main.py`, integration and producer scope tests, CLI and browser |
| 18 | Bounded SSE, lifecycle/progress and audit invalidation, REST reconciliation | Implemented and verified | `stream`, `stream_state`, Zod client and browser navigation |
| 18 | Per-finding delivery or durable cursor replay | Missing | Ledger revision triggers bounded REST reload |
| 19–21, 34 | Responsive console, light/dark, keyboard and usability | Partially implemented | Playwright layout suite and captures; screen-reader and full controls audit incomplete |
| 22–23 | Actual call counts, UTC date filters/history and processing metrics | Implemented and verified | `Store.history`, date-boundary/multiple-findings tests and browser |
| 23 | Deep per-tenant process/worker telemetry | Partially implemented | Workload progress and bounded slots; no queue instrumentation |
| 24–25 | Call explorer, evidence anchors, payloads, state and provenance | Implemented and verified | Authenticated/fixture/import labels, browser anchored evidence and export |
| 25 | Imported or authenticated raw transcripts in console | Explicitly outside standalone evaluation scope | Only synthetic fixture text displayed; other text redacted |
| 27–29 | Finding review, adversarial runs, real simulation controls | Implemented and verified | Persistence and browser tests |
| 27–30 | All advanced sorting/filter combinations | Partially implemented | Selected decision, search, review and severity filters implemented |
| 30, 36 | Benchmark and accuracy records, latency, confusion matrices | Implemented and verified | Versioned JSON artifacts, Benchmark Center and tests |
| 32–33 | Runtime limits, frontend query and error recovery | Implemented and verified | System view and React Query; reload/error cases in browser |
| 37–38 | Core, SQLite and HTTP performance; realistic scaling analysis | Implemented and verified | Repeated core/SQLite measurements, bounded HTTP concurrency, simultaneous reads |
| 37 | 100k persisted workload, HTTP memory, instrumented queue depth | Implemented but insufficiently verified | Harness exercised on smaller workloads; resource and saturation measurement missing |
| 39–41 | Pytest/Hypothesis, Vitest, Chromium workflows and visual QA | Implemented and verified | Phase 2 report; comprehensive assistive tool audit still open |
| 42 | Three-minute evaluation routine, offline sample, non-root and health | Implemented and verified | Uncached application-layer build and cached runtime; base images available |
| 43 | CI configuration and hosted result | Implemented but insufficiently verified | Workflow prepared; local equivalents pass; hosted job unexecuted |
| 44–49 | README, eight-section report, AI log, ADR, defense, CLI | Implemented and verified | Documentation and measured artifacts; candidate fields and SHA intentionally pending |
| 50–52 | Local-only delivery, explicit limitations and final report | Implemented and verified | No Git metadata or external delivery; Phase 2 report and rubric estimate |

