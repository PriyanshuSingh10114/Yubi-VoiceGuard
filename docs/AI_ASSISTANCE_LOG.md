# AI assistance audit log

**Tool** Codex. Codex authored the architecture, policy and event validation, replay engine, storage, API, simulator, benchmark harness, React console, and verification artifacts. Verification uses pytest/Hypothesis, Ruff, Vitest/ESLint/TypeScript, Playwright Chromium, and Docker.

## Evidence projection integrity

The initial AI-authored verifier traversed the ledger and bound accepted events, immutable revisions and policy snapshots. It did not compare the mutable call read model that serves API responses. A regression test altered a recorded violation to PASS in the read model and replaced its body with an empty object. Before the fix, pytest reported `assert True is False` because the verifier returned valid.

The verifier now accumulates the latest revision hash for each tenant/call and compares that hash and key projection columns with the served record. It also checks for missing and unexpected projections. `tests/test_regression.py::test_integrity_covers_served_call_projection` fails on the original code and passes after the correction.

## Dashboard aggregation

The initial AI-authored dashboard grouped outcomes in SQLAlchemy, then passed a live CursorResult to `dict()`. On the browser workflow, `/dashboard/summary` returned 500 and the metric cards disappeared. Re-running `Store.summary` directly reproduced `TypeError: 'CursorResult' object is not subscriptable`. The implementation materializes tuple rows before building the count map. The integration test now verifies successful aggregation, the persisted violation count and reported P95 on a single recorded call.


## Phase 2 verified changes

- A delivery retry previously consulted the current policy hash and could create a new result after a policy change. This let ordinary ingestion implicitly re-evaluate historical findings. Store.ingest now pins ordinary replay to the persisted policy and returns the existing duplicate result. The explicit re-audit endpoint records a new ledger-bound revision. See test_pinned_policy_duplicate_late_and_explicit_reaudit.
- The review ledger entry was valid even if the UI-facing review row had been modified. Store.verify now compares both the finding ID and the full review body, and checks event projection metadata and counts. The Phase 2 corruption regression exercises review edits, policy edits, event edits, ledger duplication, reordering, intermediate deletion, and tail deletion.
- Chromium reproduced document overflow at 390 px after the history chart was added. The chart grid now constrains its intrinsic width during responsive recalculation. Both visual-matrix and operator workflows check the corrected layout.

## Full-ledger writer lock

The original verifier used the store's write-transaction helper. On SQLite this acquired a reserved writer lock for the complete ledger traversal, including validation of each referenced event. The 100,000-entry audit took 532.98 seconds in the earlier acceptance run. The verifier now uses an explicit WAL read snapshot and bounded evidence queries. The concurrency regression in tests/test_phase2.py proves that a writer can commit while a verification is paused on its original snapshot.

## Signed ingestion under SQLite contention

The 100,000-call signed benchmark and a separate diagnostic run saw failed primary requests. The diagnostic container logged database is locked when SQLAlchemy issued BEGIN IMMEDIATE. The store now queues in-process SQLite writers before database connection checkout. When an external writer keeps SQLite busy, the API returns HTTP 503 with Retry-After. A regression in tests/test_producer.py verifies that the same signed envelope can succeed after the busy response and has revision one.
