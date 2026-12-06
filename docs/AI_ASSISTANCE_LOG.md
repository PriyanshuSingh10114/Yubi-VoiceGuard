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
