# VoiceGuard

[![Python 3.12](https://img.shields.io/badge/Python-3.12-2563a6.svg?logo=python&logoColor=white)](#local-development-and-tests)
[![React 19](https://img.shields.io/badge/React-19-087ea4.svg?logo=react&logoColor=white)](#console-workflow)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-1764a7.svg?logo=docker&logoColor=white)](#run-the-sample-evaluation)
[![Night mode](https://img.shields.io/badge/Theme-Night_Mode-312e81.svg)](docs/screenshots/product-correction/overview-dark.png)

VoiceGuard independently audits structured financial voice-agent calls and preserves the evidence behind each decision. It runs locally with synthetic workloads, an offline heuristic evaluator, and a React operations console.

**Yubi Engineering Campus Challenge · Problem 4 — AI Voice Agent Safety & Invariant Verification**

> Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches.

## Run the sample evaluation

Requires Docker Desktop or a Docker engine with Compose. From the repository root:

```sh
docker compose up --build
```

Open `http://127.0.0.1:8000`. The entry point audits ten bundled calls and 24 trusted synthetic calls, checks each result against its fixture label, and verifies the evidence ledger before serving the console. Compose retains the database in a named volume. First build downloads pinned images and packages. The built image runs offline. For a finite evaluation with an isolated database and a nonzero exit on any decision mismatch or ledger failure:

```sh
docker compose run --build --rm -e VOICEGUARD_DB=sqlite:////tmp/evaluation.db voiceguard python scripts/evaluation.py --check
```

## Worked investigation

Open **Open worked investigation** on Overview to persist and inspect a fictional billing call. Use the event replay controls to step back from the disclosure to consent revocation, then compare the deterministic findings with the heuristic conversation alert. Tenant 1 can generate a historical workload from Audit Activity when the selected window has insufficient history. [Product verification and demonstration workflow](docs/FINAL_PRODUCT_CORRECTION.md)

## Local development and tests

Requires Python 3.12, uv, and Node 22. Commands work in PowerShell and POSIX shells. Use `npm.cmd` in PowerShell if execution policy blocks the npm shim.

```sh
uv sync --locked
npm --prefix frontend ci
npm --prefix frontend run build
uv run --locked python scripts/evaluation.py
```

Develop the Vite frontend with `npm --prefix frontend run dev` while Uvicorn is listening on port 8000. Vite proxies the API. The integrated console uses the built site. API documentation is at `http://127.0.0.1:8000/docs`.

```sh
uv run --locked ruff check src tests scripts migrations
uv run --locked pytest --basetemp=.test-tmp -q
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

For Playwright, install Chromium using `npx --prefix frontend playwright install chromium`, launch the built app on port 8123 with a fresh database, and run `npm --prefix frontend run e2e`. See [CI](.github/workflows/ci.yml) for its Linux setup.

## Evaluate unseen data

```sh
uv run --locked voiceguard audit --input data/samples/calls.jsonl
uv run --locked voiceguard simulate --calls 1000 --seed 42
uv run --locked voiceguard benchmark --calls 10000
uv run --locked voiceguard --db sqlite:///benchmark.db benchmark --calls 1000 --persist
uv run --locked voiceguard verify-integrity
uv run --locked voiceguard validate-policy policies/default.yaml
```

The CLI writes JSON. Exit 0 means evaluation completed, including calls with violations. Exit 1 means failed integrity verification. Exit 2 means input or argument failure. The shipped [event schema](data/event.schema.json) describes the wire fields. The runtime adds event-to-payload validation. YAML policies have a fixed operator allowlist. Use global `--policy PATH` before the CLI subcommand to load an alternate validated snapshot.

## Console workflow

1. Open Simulation Studio and start a synthetic workload. Enable individual replay to persist an audit revision at each event arrival. Pause, resume and cancel at call boundaries.
2. Open Call Explorer and filter for violations. Click a call to inspect findings and redacted event evidence. Imports inherit the tenant selected in the header.
3. Run a fixture in Adversarial Lab, or use Violation Center to acknowledge, escalate or dismiss a finding while keeping its original evidence.
4. Run a core or persistence profile in Benchmark Center. Verify the ledger from Audit Trail.

## Verification architecture

```mermaid
flowchart LR
    I[Structured events] --> V[Validation and ordering]
    V --> R[Call state replay]
    P[Compiled policy] --> R
    R --> F[Findings and decision]
    F --> D[(SQLite evidence ledger)]
    D --> A[REST and SSE]
    A --> U[Operations console]
```

The engine checks authentication, consent, tenant targets, tool authorization, logical deduplication, financial approvals, escalation deadlines, terminal lifecycle, evidence references, per-call state isolation, and policy version consistency. Confirmed violations dominate incompleteness, heuristic review and pass. A pass covers configured checks against available evidence. [Invariant definitions and traceability](docs/POLICY_SPECIFICATION.md)

The default deployment assumes a single local operator. Public JSON cannot establish privileged authentication evidence. The internal simulator supplies trusted synthetic provenance. Configured signed producers can submit structured evidence under tenant- and event-scoped keys. Transcript heuristics remain subject to human review. The ledger is tamper-evident under the stated threat model. [Threat model](docs/THREAT_MODEL.md)

## Phase 2 results

Producer requests can be signed using tenant-bound HMAC keys with transactional replay protection. The local operator console remains the default standalone mode. Dashboard ranges use persisted UTC call start times. The Benchmark Center shows separate deterministic and semantic confusion matrices and recorded HTTP results. [Producer protocol](docs/PRODUCER_PROTOCOL.md) · [Traceability](docs/PHASE2_TRACEABILITY.md) · [Phase 2 verification report](docs/PHASE2_REPORT.md)

The Phase 2 core verification reproduced 100,000 calls in 47.35 seconds at 2,112.1 calls/s. SQLite processed 10,000 calls at 116.7 calls/s. Sustained loopback HTTP ingestion processed 2,000 calls at 77.6 calls/s with 120.81 ms request P95 and no errors or timeouts. A direct SQLite read independently confirmed all 2,000 records.

The deterministic fixture suite recorded 36 true positives, 24 true negatives and 3 incomplete cases. The separate semantic dataset recorded 6 true positives, 8 true negatives, 1 false positive, 3 false negatives and 2 ambiguous cases, for F1 0.75. [Measurement and definitions](docs/PHASE2_EVALUATION.md)

## Phase 1 performance baseline

Windows 11, Intel Core i7-1360P with 16 logical processors, CPython 3.12.16 and local SQLite WAL. Rates include synthetic workload generation. P95 starts after generation. Each table row is one executed run.

| Workload | Calls | Workers | Calls/s | P95 |
| --- | ---: | ---: | ---: | ---: |
| Core | 100 | 1 | 3,355.0 | 0.111 ms |
| Core | 1,000 | 1 | 1,975.9 | 0.250 ms |
| Core | 10,000 | 1 | 2,257.9 | 0.303 ms |
| Core | 10,000 | 4 | 1,970.0 | 0.304 ms |
| Core | 100,000 | 1 | 2,075.8 | 0.330 ms |
| SQLite persistence | 1,000 | 1 | 98.7 | 17.113 ms |
| SQLite persistence | 1,000 | 4 | 110.8 | 22.452 ms |
| SQLite persistence | 10,000 | 1 | 121.4 | 15.158 ms |

The 100,000-call core run took 48.17 seconds. The 10,000-call SQLite run took 82.40 seconds. A second 10,000-call core run measured 1,815.4 calls/s and 0.383 ms P95. A daily average of 100,000 calls is 1.157 calls/s. Production capacity depends on peak traffic, event fan-out, evidence size, and replay cost. The measurement does not characterize real-world detection accuracy. [Raw results](benchmarks/results) · [Methodology](docs/BENCHMARK_METHODOLOGY.md)

## Browser screenshots

Gate 1 is the shared shell and Safety Operations overview. [Dark desktop](docs/screenshots/final-ui/overview-dark.png) · [Light desktop](docs/screenshots/final-ui/overview-light.png) · [Dark laptop](docs/screenshots/final-ui/overview-laptop.png) · [Mobile](docs/screenshots/final-ui/overview-mobile.png) · [Gate 1 before](docs/screenshots/final-ui/before-overview.png) · [Gate 1 report](docs/FINAL_FRONTEND_REPORT.md)

Previous visual-system captures:

[Overview light](docs/screenshots/visual-system/overview-light.png) · [Overview dark](docs/screenshots/visual-system/overview-dark.png) · [Evidence inspector](docs/screenshots/visual-system/evidence-inspector.png) · [Mobile evidence](docs/screenshots/visual-system/mobile-evidence.png) · [Benchmark center](docs/screenshots/visual-system/benchmark-center.png) · [Before](docs/screenshots/visual-system/before-matrix.png) · [After](docs/screenshots/visual-system/after-matrix.png)

See the [visual system and verification report](docs/VISUAL_SYSTEM.md) for the route and screenshot inventory.

[Independent acceptance audit](docs/FINAL_ACCEPTANCE_AUDIT.md) · [Final engineering hardening](docs/FINAL_ENGINEERING_HARDENING.md)

## Repository and limitations

- `src/voiceguard/` contains the schema, policy compiler, verifier, storage, API, jobs, fixtures and CLI.
- `frontend/` contains the React operations console, Vitest tests and Playwright workflows.
- `tests/`, `migrations/` and `benchmarks/results/` hold regression tests, the initial Alembic schema and measured benchmark artifacts.
- `policies/` and `data/` contain the default policy and sample contract.

Production tenant identity, upstream attestation, external ledger anchoring, deep queue telemetry and a verified PostgreSQL deployment remain outside the local evaluation. Findings are scanned from current call projections and are not optimized for large cross-call searches. See [architecture](docs/ARCHITECTURE.md), [API reference](docs/API_REFERENCE.md), [technical defense](docs/TECHNICAL_DEFENSE.md), the [delivery report](docs/DELIVERY_REPORT.md), and the [submission](SUBMISSION.md).

## Author

**Priyanshu Singh** ? VIT Bhopal University ? 23BCY10114

[GitHub profile](https://github.com/PriyanshuSingh10114) ? [VoiceGuard repository](https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard)
