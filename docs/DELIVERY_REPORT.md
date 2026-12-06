# VoiceGuard delivery verification

The application includes typed JSON/JSONL ingestion, configurable YAML policies, deterministic sequence replay, supporting offline text rules, SQLite WAL persistence, append-oriented evidence, an API, a CLI, and a ten-route React console with call evidence details. The simulator defines 22 scenario families and can commit either one call at a time or each arrival as a separate revision.

## Run and verify

```sh
docker compose up --build
uv run --locked pytest --basetemp=.test-tmp -q
uv run --locked ruff check src tests scripts migrations
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

The console is served at `http://127.0.0.1:8000`. Initial Alembic upgrade, CLI evidence verification and policy validation ran locally. Python dependencies resolve from `uv.lock` and the frontend Docker stage installs from `package-lock.json`. All three base images are pinned by digest. The container runs as a non-root user.

## Measured results

| Check | Result |
| --- | --- |
| Python | 35 pytest cases passed, including Hypothesis, concurrency, streaming, temporal boundaries and tamper regression. Starlette emitted a compatibility deprecation warning in the test client. |
| Frontend | TypeScript production build, ESLint, two Vitest tests and two Playwright Chromium workflows passed. |
| Container cold build | Initial build with base downloads measured 50.79 seconds. |
| Container rebuild and ready | Final Compose build with cached dependencies and readiness measured 24.47 seconds. The console HTML, summary and ledger endpoint returned success. |
| Offline container | The final container evaluated 34 calls in 0.395 seconds with networking disabled and verified 34 ledger records. |
| 100,000-call core | 48.17 seconds, 2,075.8 calls/s, 0.330 ms P95. |
| 10,000-call SQLite persistence | 82.40 seconds, 121.4 calls/s, 15.158 ms P95. |
| Hosted CI | Workflow configured. Hosted status is unavailable in this workspace. |

Benchmarks ran on Windows 11, Core i7-1360P, CPython 3.12.16 and local SQLite WAL. See [raw measurements](../benchmarks/results) and [methodology](BENCHMARK_METHODOLOGY.md).

## Engineering decisions and remaining scope

Persistent results bind each replay to a policy snapshot. Local per-call state and transaction boundaries isolate concurrent processing. A retry with identical evidence has one logical effect. Uploaded actor labels cannot grant authorization. Optional shared-key access is designed for API clients. Production tenant identity, trusted producer integration and remote ledger checkpointing are still required for multi-user deployment.

The current SSE signal requests REST refresh. Push delivery of typed job or finding updates, dashboard history, an exhaustive invariant boundary matrix, advanced policy/violation filtering and large-scale index-backed finding queries remain incomplete. PostgreSQL, external semantic evaluation, 100,000 persisted calls, and full HTTP load testing were not verified. Synthetic performance and decisions describe the fixture workload.

Regressions caught a ledger projection verification gap and a dashboard summary conversion error. Both now have automated checks. [AI assistance log](AI_ASSISTANCE_LOG.md)

The submission is 474 whitespace-delimited words. Verified candidate name, roll identifier, repository URL, and frozen commit SHA are pending. There is no Git metadata in the workspace. [Submission](../SUBMISSION.md)

