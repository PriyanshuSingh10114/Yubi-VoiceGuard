# Development progress

## Plan and acceptance criteria

1. Validate typed, bounded inputs and compile immutable policy snapshots.
2. Replay canonical events into isolated state, reject conflicts, preserve findings, and report missing evidence.
3. Define independent fixture labels and commit accepted events and derived revisions atomically.
4. Exercise replay, API, concurrency and tamper detection through automated tests.
5. Connect the operations console to persistence and verify it using a real browser.
6. Run quantitative workloads, verify packaging and record evidence and gaps.

The first vertical slice was a synthetic call replayed against the default policy, persisted and retrieved by call ID.

## Executed work

- Domain and policy compilation, deterministic replay, semantic advisory matching and 22 synthetic scenario families were implemented first.
- SQLite evidence transactions, FastAPI and the CLI were added and verified. PostgreSQL deployment remains unverified.
- Found and corrected a read-model integrity defect and a dashboard result-conversion defect. Regression evidence appears in the AI assistance log.
- Backend unit, property, scenario, concurrent retry, temporal boundary and integration tests pass under Python 3.12.16. Pytest temporary files are kept in the workspace because the host's default pytest temp directory is inaccessible.
- The compiled frontend, ESLint and two Vitest tests passed. Two Chromium workflows passed after the dashboard summary and chart fixes. They cover simulation lifecycle, evidence, filters, benchmarking, integrity, theming, responsive navigation, empty states and JSONL import.
- One-worker and four-worker runs produced raw measurements. The 100,000-call core run completed. Larger persisted and HTTP workloads remain unmeasured.
- The first Docker image built in 50.79 seconds and ran its sample evaluator with container networking disabled in 0.47 seconds. The final cached Compose startup took 24.47 seconds. The readiness endpoint, dashboard totals, served HTML, and ledger verification passed. The offline sample evaluator independently processed 34 calls.

