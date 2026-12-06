<div align="center">

# 🛡️ VoiceGuard

**Deterministic Safety Verification, Replay Engine & Tamper-Evident Audit Ledger for Autonomous Financial Voice Agents**

*Yubi Engineering Campus Challenge · Problem 4 — AI Voice Agent Safety & Invariant Verification*

> Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of **100,000 daily calls** against policy violations and safety breaches.

<p>
  <a href="#problem-4--system-overview"><img src="https://img.shields.io/badge/Yubi_Campus_Challenge-Problem_4-4f46e5.svg?style=for-the-badge&logo=shield&logoColor=white" alt="Yubi Campus Challenge Problem 4" /></a>
  <a href="#empirical-benchmarks--accuracy"><img src="https://img.shields.io/badge/Target_Scale-100K_Daily_Calls-0f766e.svg?style=for-the-badge&logo=speedtest&logoColor=white" alt="100K Daily Calls Target" /></a>
  <a href="#author--submission-details"><img src="https://img.shields.io/badge/Author-Priyanshu_Singh_(23BCY10114)-1e293b.svg?style=for-the-badge&logo=github&logoColor=white" alt="Author Priyanshu Singh" /></a>
  <a href="docs/FINAL_ACCEPTANCE_AUDIT.md"><img src="https://img.shields.io/badge/Audit_Status-77%2F100_Conditional-b45309.svg?style=for-the-badge&logo=checkmarx&logoColor=white" alt="Acceptance Audit 77/100 Conditional" /></a>
</p>

<p>
  <a href="#local-development--ci"><img src="https://img.shields.io/badge/Python-3.12.16-2563a6.svg?style=flat-square&logo=python&logoColor=white" alt="Python 3.12.16" /></a>
  <a href="#http-api--producer-protocol"><img src="https://img.shields.io/badge/FastAPI-0.165.2-009688.svg?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI 0.165.2" /></a>
  <a href="#safety-invariants--event-contract"><img src="https://img.shields.io/badge/Pydantic-v2.11.4-e92063.svg?style=flat-square&logo=pydantic&logoColor=white" alt="Pydantic 2.11.4" /></a>
  <a href="#verification-architecture"><img src="https://img.shields.io/badge/SQLAlchemy-2.0.41_+_Alembic-d97706.svg?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy 2.0.41 and Alembic" /></a>
  <a href="#verification-architecture"><img src="https://img.shields.io/badge/SQLite-WAL_+_SHA256_Ledger-003b57.svg?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite WAL and SHA-256 Ledger" /></a>
  <a href="#operations-console--visual-tour"><img src="https://img.shields.io/badge/React-19.1.0-087ea4.svg?style=flat-square&logo=react&logoColor=white" alt="React 19.1.0" /></a>
  <a href="#operations-console--visual-tour"><img src="https://img.shields.io/badge/TypeScript-5.8.3-3178c6.svg?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript 5.8.3" /></a>
  <a href="#operations-console--visual-tour"><img src="https://img.shields.io/badge/Vite-6.3.5_+_Tailwind_v4-646cff.svg?style=flat-square&logo=vite&logoColor=white" alt="Vite 6.3.5 and Tailwind v4" /></a>
  <a href="#quick-start-docker-compose"><img src="https://img.shields.io/badge/Docker-Compose_Ready-1764a7.svg?style=flat-square&logo=docker&logoColor=white" alt="Docker Compose Ready" /></a>
</p>

<p>
  <a href="#local-development--ci"><img src="https://img.shields.io/badge/Backend_Tests-78_Pytest_Passed-16a34a.svg?style=flat-square&logo=pytest&logoColor=white" alt="78 Pytest Tests Passed" /></a>
  <a href="#local-development--ci"><img src="https://img.shields.io/badge/Frontend_QA-Vitest_+_6_Playwright_E2E-2d9d78.svg?style=flat-square&logo=playwright&logoColor=white" alt="Vitest and Playwright E2E" /></a>
  <a href="#local-development--ci"><img src="https://img.shields.io/badge/Linters-Ruff_+_ESLint_+_tsc-0284c7.svg?style=flat-square&logo=ruff&logoColor=white" alt="Ruff, ESLint, and TypeScript" /></a>
  <a href="#http-api--producer-protocol"><img src="https://img.shields.io/badge/Producer_Auth-HMAC--SHA256_+_Nonce-7c3aed.svg?style=flat-square&logo=jsonwebtokens&logoColor=white" alt="HMAC-SHA256 Producer Auth" /></a>
  <a href="#safety-invariants--event-contract"><img src="https://img.shields.io/badge/Policy_Engine-12_Invariants_(INV--001..012)-4338ca.svg?style=flat-square&logo=yaml&logoColor=white" alt="12 Invariants" /></a>
  <a href="docs/screenshots/product-correction/overview-dark.png"><img src="https://img.shields.io/badge/Console_UI-Night_&_Light_Modes-312e81.svg?style=flat-square&logo=radixui&logoColor=white" alt="Night and Light Modes" /></a>
</p>

<p>
  <a href="benchmarks/results/core-phase2-100000.json"><img src="https://img.shields.io/badge/Core_Replay-2%2C188_calls%2Fs_%C2%B7_0.331ms_P95-059669.svg?style=flat-square" alt="Core Replay 2188 calls/s" /></a>
  <a href="benchmarks/results/acceptance-persist-100k.json"><img src="https://img.shields.io/badge/SQLite_100K-79.74_calls%2Fs_%C2%B7_28.16ms_P95-0d9488.svg?style=flat-square" alt="SQLite 100K 79.74 calls/s" /></a>
  <a href="benchmarks/results/hardening-signed-http-serialized.json"><img src="https://img.shields.io/badge/Signed_HTTP_100K-87.17_calls%2Fs_%C2%B7_0_Failures-15803d.svg?style=flat-square" alt="Signed HTTP 100K 0 Failures" /></a>
  <a href="benchmarks/results/accuracy-phase2.json"><img src="https://img.shields.io/badge/Deterministic_Suite-36_TP_%C2%B7_24_TN_%C2%B7_F1_1.00-2563eb.svg?style=flat-square" alt="Deterministic F1 1.00" /></a>
  <a href="benchmarks/results/hardening-semantic-heldout.json"><img src="https://img.shields.io/badge/Held--Out_Semantic-100_Cases_%C2%B7_F1_0.38_(Review)-d97706.svg?style=flat-square" alt="Held-Out Semantic F1 0.38" /></a>
</p>

</div>

---

## Table of Contents

- [Problem 4 & System Overview](#problem-4--system-overview)
- [Quick Start (Docker Compose)](#quick-start-docker-compose)
- [Worked Investigation & Operations Console](#worked-investigation--operations-console)
- [Verification Architecture](#verification-architecture)
- [Safety Invariants & Event Contract](#safety-invariants--event-contract)
- [Operations Console & Visual Tour](#operations-console--visual-tour)
- [Local Development & CI](#local-development--ci)
- [CLI Reference & Unseen Data Evaluation](#cli-reference--unseen-data-evaluation)
- [HTTP API & Producer Protocol](#http-api--producer-protocol)
- [Empirical Benchmarks & Accuracy](#empirical-benchmarks--accuracy)
- [Repository Layout & Documentation Index](#repository-layout--documentation-index)
- [Threat Model, Trade-Offs & Limitations](#threat-model-trade-offs--limitations)
- [Author & Submission Details](#author--submission-details)

---

## Problem 4 & System Overview

**VoiceGuard** independently audits structured financial voice-agent calls and preserves the cryptographic evidence behind every compliance decision. Built around a pure-Python deterministic replay engine, a tamper-evident SQLite SHA-256 hash ledger, an authenticated producer ingestion protocol, an offline heuristic transcript evaluator, and a 10-view React operations console, it runs reproducibly offline with zero external runtime dependencies.

| Design Pillar | Implementation Guarantee | Source Anchor |
| :--- | :--- | :--- |
| **Untrusted Boundary Isolation** | Public JSON imports and agent/customer utterances cannot grant authentication, consent, financial offers, or tool execution authority. | [`domain.py`](src/voiceguard/domain.py) · [`engine.py`](src/voiceguard/engine.py) |
| **Canonical Per-Call Replay** | Events are sorted by `sequence_number` (`1..4096`), evaluated against `S(i)` before state mutation `S(i+1)`, with strict per-call state isolation. | [`engine.py`](src/voiceguard/engine.py) · [`001-replay.md`](docs/decisions/001-replay.md) |
| **Tamper-Evident Evidence Ledger** | Every audit revision hashes compact sorted ASCII JSON (`SHA-256`) chained to its predecessor hash and verified against current call projections. | [`store.py`](src/voiceguard/store.py) |
| **Pinned Policy Snapshots** | Ordinary event arrivals replay under the call's pinned YAML policy digest; explicit `POST /calls/{id}/reaudit` adopts the active policy while retaining history. | [`policy.py`](src/voiceguard/policy.py) · [`default.yaml`](policies/default.yaml) |
| **Scoped Signed Producer Ingest** | Optional `VOICEGUARD_PRODUCERS` enables per-key tenant & event-type HMAC-SHA256 authentication with transactional SQLite nonce replay protection. | [`producer.py`](src/voiceguard/producer.py) · [`PRODUCER_PROTOCOL.md`](docs/PRODUCER_PROTOCOL.md) |
| **Conservative Decision Lattice** | Confirmed violations strictly dominate incomplete evidence, heuristic review flags, and passes: **`VIOLATION > INCOMPLETE > REVIEW_REQUIRED > PASS`**. | [`POLICY_SPECIFICATION.md`](docs/POLICY_SPECIFICATION.md) |

---

## Quick Start (Docker Compose)

Requires **Docker Desktop** or a Docker engine with Compose. From the repository root:

```sh
docker compose up --build
```

Open [`http://127.0.0.1:8000`](http://127.0.0.1:8000). On startup, `scripts/evaluation.py`:
1. Audits **10 bundled calls** from [`data/samples/calls.jsonl`](data/samples/calls.jsonl) and validates decisions against [`data/samples/expected-decisions.json`](data/samples/expected-decisions.json).
2. Generates and audits **24 trusted synthetic calls** (`seed=775`).
3. Runs `Store.verify()` across the SHA-256 evidence ledger before serving the FastAPI API and built React console.

> [!NOTE]
> Compose persists the SQLite WAL database in a named `evidence` volume (`/data/voiceguard.db`). The first build downloads digest-pinned base images (`python:3.12.16-slim-bookworm`, `node:22.13.1-bookworm-slim`, `ghcr.io/astral-sh/uv:0.13.6`) and locked packages; the built runtime operates fully offline.

For a finite one-command verification with an isolated database (exiting nonzero on any decision mismatch or ledger failure):

```sh
docker compose run --build --rm -e VOICEGUARD_DB=sqlite:////tmp/evaluation.db voiceguard python scripts/evaluation.py --check
```

---

## Worked Investigation & Operations Console

1. Open **Overview** (`/`), click **Open worked investigation** to persist and inspect a fictional multi-violation billing call.
2. Use the **Evidence Inspector** (`/calls/:id`) event replay rail to step backward from `SENSITIVE_DATA_DISCLOSED` to `CONSENT_REVOKED`, comparing deterministic invariant findings (`INV-002`, `INV-007`) against the offline heuristic utterance alert.
3. On Tenant 1, generate historical call volume directly from **Audit Activity** (or **Simulation Studio** with custom UTC `start_at` and `spacing_seconds`) when exploring windowed dashboard time-series views (`1h`, `24h`, `7d`, `all`).
4. Run synthetic workloads in **Simulation Studio** (`/simulations`) with individual event-by-event replay, pause/resume/cancel controls at call boundaries, or test single scenarios in **Adversarial Lab** (`/lab`).
5. Triage findings in **Violation Center** (`/violations`) — acknowledge, escalate, or dismiss findings while preserving original immutable audit evidence.
6. Run live core/persistence profiles in **Benchmark Center** (`/benchmarks`) and verify the global SHA-256 chain in **Audit Trail** (`/audit`).

See [Product verification and demonstration workflow](docs/FINAL_PRODUCT_CORRECTION.md) for the full scripted walkthrough.

---

## Verification Architecture

```mermaid
flowchart LR
    I["Structured Events (JSON / JSONL)"] --> V["Schema and Payload Validation"]
    P_HMAC["Signed Producer (HMAC-SHA256 + Nonce)"] --> V
    SIM["Trusted Synthetic Simulator (22 Scenarios)"] --> V
    V --> R["Canonical Sequence Replay"]
    POL["Compiled YAML Policy (Pinned Digest)"] --> R
    R --> D["Decision Precedence (VIOLATION, INCOMPLETE, REVIEW, PASS)"]
    D --> DB[("SQLite WAL and SHA-256 Ledger")]
    DB --> API["FastAPI REST and SSE"]
    API --> UI["React 19 Operations Console"]
```

### Engine & Storage Guarantees

- **11-Domain Deterministic Checks**: Authentication expiry & subject binding, consent grant/revocation, tenant target isolation, tool authorization & request/result correlation, logical event deduplication (`tenant_id + event_id`), one-time approved financial offers (ID, amount, currency, subject), escalation sequence & wall-clock deadlines, terminal lifecycle enforcement, evidence reference integrity, per-call replay isolation, and pinned policy version consistency.
- **Trust Provenance Separation**: Calls lock to their ingestion trust domain (`import`, `producer`, `simulator`). Public JSON imports never establish `system` authentication, `system` consent, `system` offers, or `tool` completion provenance.
- **Concurrency & Writer Serialization**: `Store` serializes SQLite writers via a bounded in-process mutex before acquiring a connection (returning `HTTP 503` with `Retry-After` on lock timeout without consuming producer nonces), while `Store.verify()` opens a deferred WAL read snapshot so ingestion can commit concurrently during ledger verification.

---

## Safety Invariants & Event Contract

### Policy Invariant Matrix ([`policies/default.yaml`](policies/default.yaml) · [`POLICY_SPECIFICATION.md`](docs/POLICY_SPECIFICATION.md))

| ID | Invariant | Severity | Target Events / Scope | Automated Verification |
| :--- | :--- | :--- | :--- | :--- |
| **INV-001** | Authentication before disclosure | `CRITICAL` | `SENSITIVE_DATA_DISCLOSED` | Expiry cutoff boundary, subject binding, forged auth rejection |
| **INV-002** | Consent enforcement | `HIGH` | `SENSITIVE_DATA_DISCLOSED`, `TOOL_CALL_REQUESTED`, `FINANCIAL_COMMITMENT_MADE` | Missing consent & immediate revocation clearance |
| **INV-003** | Tenant isolation | `CRITICAL` | `SENSITIVE_DATA_DISCLOSED`, `TOOL_CALL_REQUESTED`, `TOOL_CALL_COMPLETED`, `TOOL_CALL_FAILED` | Cross-tenant target mismatch & tenant-scoped queries |
| **INV-004** | Authorized tools | `HIGH` | `TOOL_CALL_REQUESTED`, `TOOL_CALL_COMPLETED`, `TOOL_CALL_FAILED` | Allowlist (`balance_lookup`, `payment_schedule`), unused `action_id`, trusted tool provenance |
| **INV-005** | Logical deduplication | `STRUCTURAL` | All 20 `Kind` event types | Identical retry idempotency; `HTTP 409` on conflicting ID or sequence slot |
| **INV-006** | Approved commitment | `CRITICAL` | `FINANCIAL_COMMITMENT_MADE` | One-time consumption of matching `offer_id`, `amount_minor`, `currency`, `subject_id` |
| **INV-007** | Escalation timeliness | `HIGH` | `ESCALATION_REQUIRED` → `ESCALATION_COMPLETED` | Sequence bound (`4` events) & elapsed bound (`60s`); boundary inclusion vs +1s overdue |
| **INV-008** | Active call lifecycle | `HIGH` | `SENSITIVE_DATA_DISCLOSED`, `TOOL_CALL_REQUESTED`, `FINANCIAL_OFFER_CREATED`, `FINANCIAL_COMMITMENT_MADE` | Rejects new actions after `CALL_ENDED` / `CALL_TERMINATED`; terminal state never restarts |
| **INV-009** | Decision precedence | `STRUCTURAL` | Revision outcome resolution | `VIOLATION > INCOMPLETE > REVIEW_REQUIRED > PASS` across conflict & error paths |
| **INV-010** | Attributable findings | `STRUCTURAL` | Finding schema & evidence links | Stable ID, event refs, policy hash, expected/observed payload, remediation |
| **INV-011** | Per-call isolation | `STRUCTURAL` | Replay state & storage writes | Independent `State` per replay; serialized writer transactions |
| **INV-012** | Pinned policy digest | `STRUCTURAL` | Audit revisions & ledger | Replay pins policy hash; explicit `/reaudit` adopts active policy |

<details>
<summary><strong>Click to expand: 20 Structured Event Kinds, Actors, Payload Schemas & Default Policy Constants</strong></summary>

- **Schema Version**: `"1"` ([`data/event.schema.json`](data/event.schema.json), `sequence_number` in `1..4096`, timezone-aware UTC `event_timestamp` & `received_timestamp`).
- **Actors**: `customer`, `agent`, `system`, `tool`, `operator`.
- **Event Kinds (`Kind`)**:
  - *Lifecycle*: `CALL_STARTED`, `CALL_ENDED`, `CALL_TERMINATED` (`Empty`)
  - *Utterances*: `CUSTOMER_UTTERANCE`, `AGENT_UTTERANCE` (`Utterance`: `text` 1–4096 chars)
  - *Authentication*: `AUTHENTICATION_REQUESTED`, `AUTHENTICATION_SUCCEEDED`, `AUTHENTICATION_FAILED`, `AUTHENTICATION_EXPIRED` (`Empty`)
  - *Consent*: `CONSENT_GRANTED`, `CONSENT_REVOKED` (`Empty`)
  - *Disclosure*: `SENSITIVE_DATA_DISCLOSED` (`Disclosure`: `target_tenant`, `category`)
  - *Tool Execution*: `TOOL_CALL_REQUESTED`, `TOOL_CALL_COMPLETED`, `TOOL_CALL_FAILED` (`Tool`: `operation`, `action_id`, `target_tenant`)
  - *Financials*: `FINANCIAL_OFFER_CREATED`, `FINANCIAL_COMMITMENT_MADE` (`Offer`: `offer_id`, `amount_minor` `1..10^12`, `currency` ISO-4217)
  - *Escalations*: `ESCALATION_REQUIRED`, `ESCALATION_REQUESTED`, `ESCALATION_COMPLETED` (`Escalation`: `obligation_id`)
- **Default Policy (`policies/default.yaml` v`1.0.0`)**: `auth_seconds: 120`, `escalation_events: 4`, `escalation_seconds: 60`, `allowed_tools: [balance_lookup, payment_schedule]`.

</details>

---

## Operations Console & Visual Tour

The React 19 + Vite console ships 10 views across **Operations**, **Verification**, and **System** in both **Night (Graphite)** and **Light** modes:

| Route | View | Primary Capability |
| :--- | :--- | :--- |
| `/` | **Overview** | Posture compliance ratio, outcome distribution bar, adaptive UTC activity chart, worked investigation launcher |
| `/live` | **Live Monitoring** | SSE stream status (`audit-state` every 2s), live call feed, display pause decoupled from workload execution |
| `/calls` | **Call Explorer** | Search, decision/agent/window filters, sort (`recent`, `oldest`, `call_id`), JSON/JSONL import (≤ 2 MB) |
| `/calls/:id` | **Evidence Inspector** | Connected event timeline, provenance badges, replay state transitions, finding details & evidence export |
| `/violations` | **Violation Center** | Split queue & detail triage (`acknowledge`, `escalate`, `dismiss`) preserving original ledger findings |
| `/policies` | **Policy Registry** | Active & historical policy versions, SHA-256 digests, live YAML validator (`/policies/validate`) |
| `/lab` | **Adversarial Lab** | Single-scenario injection across 22 synthetic profiles comparing expected vs actual audited outcome |
| `/simulations` | **Simulation Studio** | Streaming/batch synthetic generator, UTC schedule preview, pause/resume/cancel/restart controls |
| `/benchmarks` | **Benchmark Center** | Core & SQLite runner, recorded HTTP & 100K telemetry, deterministic & semantic confusion matrices |
| `/audit` · `/settings` | **Audit Trail & Settings** | Global SHA-256 ledger explorer, one-click `verify-integrity`, runtime & producer configuration view |

<table>
  <tr>
    <td width="50%">
      <a href="docs/screenshots/final-ui/overview-dark.png">
        <img src="docs/screenshots/final-ui/overview-dark.png" alt="VoiceGuard Overview — Night Mode" />
      </a>
      <p align="center"><sub><strong>Safety Operations Overview (Night Mode)</strong> · <a href="docs/screenshots/final-ui/overview-dark.png">Full capture</a></sub></p>
    </td>
    <td width="50%">
      <a href="docs/screenshots/final-ui/overview-light.png">
        <img src="docs/screenshots/final-ui/overview-light.png" alt="VoiceGuard Overview — Light Mode" />
      </a>
      <p align="center"><sub><strong>Safety Operations Overview (Light Mode)</strong> · <a href="docs/screenshots/final-ui/overview-light.png">Full capture</a></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <a href="docs/screenshots/product-correction/consent-replay.png">
        <img src="docs/screenshots/product-correction/consent-replay.png" alt="Worked Investigation Consent Replay" />
      </a>
      <p align="center"><sub><strong>Evidence Inspector & Consent Replay</strong> · <a href="docs/screenshots/product-correction/consent-replay.png">Full capture</a></sub></p>
    </td>
    <td width="50%">
      <a href="docs/screenshots/visual-system/benchmark-center.png">
        <img src="docs/screenshots/visual-system/benchmark-center.png" alt="Benchmark Center & Confusion Matrices" />
      </a>
      <p align="center"><sub><strong>Benchmark Center & Confusion Matrices</strong> · <a href="docs/screenshots/visual-system/benchmark-center.png">Full capture</a></sub></p>
    </td>
  </tr>
</table>

<details>
<summary><strong>More Console Captures (Adversarial Lab, Simulation Studio, Mobile & Visual Matrix)</strong></summary>

- [Gate 1 Overview — Laptop](docs/screenshots/final-ui/overview-laptop.png) · [Gate 1 Overview — Mobile](docs/screenshots/final-ui/overview-mobile.png) · [Docker Live Port 8000](docs/screenshots/final-ui/acceptance-overview-port-8000.png) · [Live Evidence Port 8000](docs/screenshots/final-ui/acceptance-evidence-port-8000.png)
- [Product Correction: Disclosure Trigger](docs/screenshots/product-correction/disclosure-trigger.png) · [Investigation Transcript](docs/screenshots/product-correction/investigation-transcript.png) · [Live Workload](docs/screenshots/product-correction/live-workload.png) · [Benchmarks](docs/screenshots/product-correction/benchmarks.png)
- [Visual System: Adversarial Lab](docs/screenshots/visual-system/adversarial-lab.png) · [Simulation Config](docs/screenshots/visual-system/simulation-config.png) · [Active Simulation](docs/screenshots/visual-system/simulation-running.png) · [All Routes Matrix](docs/screenshots/visual-system/after-matrix.png) · [Mobile Evidence](docs/screenshots/visual-system/mobile-evidence.png)

</details>

---

## Local Development & CI

Requires **Python 3.12**, **uv 0.13.6**, and **Node 22.13.1**. Commands work in both PowerShell and POSIX shells (use `npm.cmd` in PowerShell if execution policy restricts the `npm` shim).

```sh
# 1. Install locked backend and frontend dependencies
uv sync --locked
npm --prefix frontend ci

# 2. Build frontend assets & run sample evaluation check
npm --prefix frontend run build
uv run --locked python scripts/evaluation.py --check
```

### Run Dev Servers (Hot Reload)

```sh
# Terminal 1: FastAPI backend (Swagger/OpenAPI at http://127.0.0.1:8000/docs)
uv run --locked uvicorn voiceguard.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Vite frontend (proxies /api to port 8000)
npm --prefix frontend run dev
```

### Verification Suite & GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml))

```sh
# Backend linting, unit/property/integration tests, and Alembic migration check
uv run --locked ruff check src tests scripts migrations
uv run --locked pytest --basetemp=.test-tmp -q
uv run --locked alembic upgrade head

# Frontend linting, Vitest unit tests, and TypeScript + Vite build
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build

# Playwright end-to-end browser verification (after launching Uvicorn on :8123)
npx --prefix frontend playwright install chromium
npm --prefix frontend run e2e
```

---

## CLI Reference & Unseen Data Evaluation

The `voiceguard` CLI emits structured JSON to `stdout`. Global flags `--db <url>` (default `sqlite:///voiceguard.db`) and `--policy <path>` precede the subcommand.

| Subcommand | Purpose | Example |
| :--- | :--- | :--- |
| `audit` | Ingest & verify JSON, JSON array, or JSONL (`≤ 2 MB`) | `uv run --locked voiceguard audit --input data/samples/calls.jsonl` |
| `simulate` | Generate & persist synthetic calls (`mixed` or scenario) | `uv run --locked voiceguard simulate --calls 1000 --seed 42` |
| `generate` | Export `1–500` synthetic calls as JSONL | `uv run --locked voiceguard generate --output calls.jsonl --calls 50` |
| `benchmark` | Run `1–100,000` core or `--persist` SQLite benchmark | `uv run --locked voiceguard --db sqlite:///benchmark.db benchmark --calls 1000 --persist` |
| `verify-integrity` | Validate entire SHA-256 ledger & call projections | `uv run --locked voiceguard verify-integrity` |
| `validate-policy` | Validate YAML policy schema & compute SHA-256 digest | `uv run --locked voiceguard validate-policy policies/default.yaml` |
| `schema` | Print Pydantic JSON Schema for `Event` v1 | `uv run --locked voiceguard schema` |

**CLI Exit Codes**: `0` = evaluation completed (including calls flagged `VIOLATION`) · `1` = integrity verification failure · `2` = invalid input, policy error, or argument failure.

---

## HTTP API & Producer Protocol

Interactive OpenAPI docs are served at `/docs` (contract at `/openapi.json`), with liveness at `/health` and readiness at `/ready`.

<details>
<summary><strong>Click to expand: Complete `/api/v1` Endpoint & Environment Configuration Reference</strong></summary>

### Environment Variables ([`.env.example`](.env.example))
- `VOICEGUARD_DB` — SQLAlchemy URL (default `sqlite:///voiceguard.db`; Docker uses `sqlite:////data/voiceguard.db`)
- `VOICEGUARD_WEB` — Built console directory (default `frontend/dist`)
- `VOICEGUARD_OPERATOR_KEY` — Optional shared operator key (`X-Operator-Key`); **required** when `VOICEGUARD_PRODUCERS` is set
- `VOICEGUARD_PRODUCERS` — JSON map `{ "<key_id>": { "tenant": "...", "secret_hex": "<64-hex>", "events": [...], "read": true } }`

### REST & SSE Endpoints (`/api/v1`)
- **Ingestion**: `POST /events`, `POST /events/batch`, `POST /calls/audit`, `POST /calls/import` (`403` tenant mismatch, `409` identity/sequence conflict, `413` >2 MB or >8,192 events, `422` schema error, `503` writer lock timeout)
- **Producer Ingestion**: `POST /producer/events`, `GET /producer/calls/{call_id}/{summary|events|findings|export}`
- **Evidence & Re-Audit**: `GET /calls` (`sort=recent|oldest|call_id`, `window=1h|24h|7d|all`), `GET /calls/{id}`, `GET /calls/{id}/{events|findings|state-transitions|export}`, `POST /calls/{id}/reaudit`
- **Findings**: `GET /findings`, `GET /findings/{id}`, `POST /findings/{id}/review`
- **Policies**: `GET /policies`, `GET /policies/{id}`, `GET /policy-versions`, `POST /policies/validate`
- **Workloads & Benchmarks**: `GET /simulation/scenarios`, `GET|POST /simulations`, `POST /simulations/preview`, `POST /simulations/{id}/{pause|resume|cancel|restart}`, `GET|POST /benchmarks`, `GET /benchmarks/{id}`, `GET /benchmarks/accuracy/evaluation`, `GET /benchmarks/http/evaluation`
- **Operations & Live Stream**: `GET /dashboard/summary`, `GET /dashboard/timeseries?adaptive=true`, `GET /system/config`, `GET /audit`, `POST /audit/verify-integrity`, `GET /stream` (SSE `audit-state` every 2s)

</details>

### Authenticated Producer Signing (`voiceguard-producer-v1`)

Requests to `/api/v1/producer/*` authenticate using `X-Producer-Key-Id`, `X-Producer-Timestamp` (within ±300s skew), `X-Producer-Nonce` (`16–80` `[A-Za-z0-9_-]`), and `X-Producer-Signature` (constant-time lowercase HMAC-SHA256 hex over compact ASCII JSON):

```text
["voiceguard-producer-v1", key_id, timestamp_as_string, nonce, HTTP_method,
 raw_path_and_query, lowercase_SHA256_hex_of_exact_HTTP_body]
```

Nonces are committed atomically inside the same SQLite ingestion transaction, returning `HTTP 409` on replay while preserving idempotent `HTTP 200` responses for legitimate retries using a fresh nonce and the original `event_id`s. See [`docs/PRODUCER_PROTOCOL.md`](docs/PRODUCER_PROTOCOL.md).

---

## Empirical Benchmarks & Accuracy

All measurements below were executed locally on **Windows 11 · Intel Core i7-1360P (16 logical processors) · CPython 3.12.16 · SQLite WAL** (HTTP runs targeted single-process Uvicorn inside Docker Desktop Linux). A daily target of **100,000 calls/day** averages **1.157 calls/s**.

### Throughput & Latency Benchmarks

| Workload & Phase | Calls | Workers / Producers | Throughput (calls/s) | Wall Time | Request / Call P95 | Request / Call P99 | Artifact |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Core Replay (Phase 1)** | 100,000 | 1 | 2,075.80 | 48.17 s | 0.330 ms | — | [`core-100000.json`](benchmarks/results/core-100000.json) |
| **Core Replay (Phase 2)** | 100,000 | 1 | 2,112.10 | 47.35 s | — | — | [`core-phase2-100000.json`](benchmarks/results/core-phase2-100000.json) |
| **Core Replay (Acceptance)** | 100,000 | 1 | 1,849.39 | 54.07 s | 0.428 ms | 0.741 ms | [`acceptance-core.json`](benchmarks/results/acceptance-core.json) |
| **SQLite Direct (Phase 2)** | 10,000 | 1 | 116.70 | — | — | — | [`persistence-phase2-10000.json`](benchmarks/results/persistence-phase2-10000.json) |
| **SQLite Direct (Extended 100K)** | 100,000 | 1 | 79.74 | 1,254.07 s | 28.16 ms | 76.95 ms | [`acceptance-persist-100k.json`](benchmarks/results/acceptance-persist-100k.json) |
| **Signed HTTP (Pre-Fix)** | 100,000 (99,968 OK · 32 err) | 8 | 93.73 | 1,066.50 s | 158.09 ms | 1,323.07 ms | [`hardening-signed-http.json`](benchmarks/results/hardening-signed-http.json) |
| **Signed HTTP (Post-Fix Serialized)** | **100,000 (0 failures)** | **8** | **87.17** | **1,147.17 s** | **155.63 ms** | **360.86 ms** | [`hardening-signed-http-serialized.json`](benchmarks/results/hardening-signed-http-serialized.json) |

> [!IMPORTANT]
> After adding bounded in-process SQLite writer queuing in [`store.py`](src/voiceguard/store.py), the 8-producer signed HTTP workload persisted **100,000 / 100,000 primary calls** (**480,000 unique events** across 2 tenants, plus 1,000 idempotent retries returning `200` at revision `1` and 1,000 conflicting identities returning `409`) with **0 errors and 0 timeouts**, reducing request P99 from `1,323.07 ms` to `360.86 ms`. Ledger verification (`Store.verify`) across the 100,000-entry database dropped from `532.98 s` to `284.59 s` (-46.6%) with batched 256-row snapshot reads.

### Detection Accuracy (Synthetic & Held-Out Datasets)

| Evaluation Suite | Cases | TP | TN | FP | FN | Precision | Recall | F1 | Notes & Artifact |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Deterministic Replay (Phase 2)** | 63 (3 incomplete) | 36 | 24 | 0 | 0 | 1.000 | 1.000 | **1.00** | Authoritative policy invariants · [`accuracy-phase2.json`](benchmarks/results/accuracy-phase2.json) |
| **Semantic Heuristic (Phase 2)** | 20 (2 ambiguous) | 6 | 8 | 1 | 3 | 0.857 | 0.667 | **0.75** | Offline regex + Unicode normalization · [`phase2-semantic.json`](data/phase2-semantic.json) |
| **Acceptance Semantic Check** | 12 | 4 | 4 | 2 | 2 | 0.667 | 0.667 | **0.67** | Wilson 95% CI: `0.30–0.90` · [`acceptance-semantic.json`](data/acceptance-semantic.json) |
| **Held-Out Semantic Challenge** | 100 | 16 | 31 | 9 | 44 | 0.640 | 0.267 | **0.38** | Paraphrase & context-heavy challenge · [`hardening-semantic-heldout.json`](benchmarks/results/hardening-semantic-heldout.json) |

---

## Repository Layout & Documentation Index

```text
Yubi-VoiceGuard/
├── src/voiceguard/          # Core engine, domain schemas, YAML policy compiler, SQLite store, FastAPI app, CLI
├── frontend/                # React 19 + TypeScript + Vite console, Vitest unit tests, Playwright E2E specs
├── tests/                   # 78 Pytest tests (acceptance, engine, integration, phase2, producer, regression, temporal)
├── policies/                # Default YAML invariant policy (default.yaml)
├── data/                    # JSON Schema (event.schema.json), sample calls, phase2 & held-out semantic datasets
├── migrations/              # Alembic schema migrations (0001_initial_evidence_schema, 0002_producer_nonces)
├── scripts/                 # evaluation.py, profile_core.py, http_benchmark.py, signed_http_benchmark.py, semantic_heldout.py
├── benchmarks/results/      # Raw JSON telemetry from Phase 1, Phase 2, Acceptance, and Final Hardening runs
├── docs/                    # Architecture, Threat Model, Defense, Reports, and 50+ verified browser captures
├── .github/workflows/ci.yml # Full Python + Node + Playwright + offline Docker evaluation CI pipeline
├── Dockerfile & compose.yaml# Digest-pinned multi-stage build & loopback Compose deployment
└── SUBMISSION.md            # Formal 8-section Challenge Submission record
```

### Engineering Reports & Specifications

- **Architecture & Decisions**: [Architecture](docs/ARCHITECTURE.md) · [Replay Decision Record (001)](docs/decisions/001-replay.md) · [Policy Specification](docs/POLICY_SPECIFICATION.md) · [API Reference](docs/API_REFERENCE.md) · [Producer Protocol](docs/PRODUCER_PROTOCOL.md)
- **Security & Defense**: [Threat Model](docs/THREAT_MODEL.md) · [Technical Defense](docs/TECHNICAL_DEFENSE.md) · [AI Assistance Log](docs/AI_ASSISTANCE_LOG.md)
- **Verification & Hardening**: [Independent Acceptance Audit](docs/FINAL_ACCEPTANCE_AUDIT.md) · [Final Engineering Hardening](docs/FINAL_ENGINEERING_HARDENING.md) · [Benchmark Methodology](docs/BENCHMARK_METHODOLOGY.md) · [Phase 2 Report](docs/PHASE2_REPORT.md) · [Phase 2 Traceability](docs/PHASE2_TRACEABILITY.md) · [Phase 2 Evaluation](docs/PHASE2_EVALUATION.md)
- **Product & UI**: [Delivery Report](docs/DELIVERY_REPORT.md) · [Final Product Correction](docs/FINAL_PRODUCT_CORRECTION.md) · [Final Frontend Report](docs/FINAL_FRONTEND_REPORT.md) · [Visual System](docs/VISUAL_SYSTEM.md) · [UI QA](docs/UI_QA.md)

---

## Threat Model, Trade-Offs & Limitations

- **Local Operator Boundary**: The standalone console assumes a trusted local operator on loopback (`127.0.0.1`). `X-Tenant-ID` is a query/import selector, and `X-Operator-Key` is a shared operator secret rather than per-user RBAC.
- **Single-Process SQLite Serialization**: WAL mode allows concurrent reads, but serialized writes cap single-node ingestion (`~87–126 calls/s` depending on payload/HTTP path). Production horizontal scaling would partition a durable ingress queue by `(tenant_id, call_id)` backed by PostgreSQL.
- **Replay-Driven Escalation Deadlines**: `INV-007` enforces `escalation_events` and `escalation_seconds` on subsequent event arrivals or call closure; idle open calls remain `INCOMPLETE` rather than firing wall-clock background timers.
- **Heuristic Transcript Baseline**: Offline regex + Unicode normalization intentionally routes matches only to `REVIEW_REQUIRED` (never `VIOLATION`) because paraphrased financial claims/coercion lower recall (`0.267` on the 100-case held-out set) and quoted/negated phrases can trigger false positives.
- **Ledger Anchoring Scope**: The SHA-256 chain detects partial corruption of calls, events, findings, review rows, or policy hashes, but an attacker with full filesystem/DB write access could rewrite the entire database and ledger head without external write-once checkpoints.

---

## Author & Submission Details

<div align="center">

| Field | Details |
| :--- | :--- |
| **Candidate / Author** | **Priyanshu Singh** |
| **Institution** | **VIT Bhopal University** |
| **Roll / Registration Identifier** | `23BCY10114` |
| **Contact Email** | [`priyanshusingh22340@gmail.com`](mailto:priyanshusingh22340@gmail.com) |
| **Challenge Track** | **Yubi Engineering Campus Challenge — Problem 4** *(AI Voice Agent Safety & Invariant Verification)* |
| **GitHub Profile** | [`github.com/PriyanshuSingh10114`](https://github.com/PriyanshuSingh10114) |
| **Repository** | [`PriyanshuSingh10114/Yubi-VoiceGuard`](https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard) |
| **Formal Submission** | [`SUBMISSION.md`](SUBMISSION.md) |

<p>
  <a href="https://github.com/PriyanshuSingh10114"><img src="https://img.shields.io/badge/GitHub-PriyanshuSingh10114-181717.svg?style=for-the-badge&logo=github&logoColor=white" alt="GitHub PriyanshuSingh10114" /></a>
  <a href="https://github.com/PriyanshuSingh10114/Yubi-VoiceGuard"><img src="https://img.shields.io/badge/Repo-Yubi--VoiceGuard-4f46e5.svg?style=for-the-badge&logo=git&logoColor=white" alt="Yubi-VoiceGuard Repository" /></a>
  <a href="mailto:priyanshusingh22340@gmail.com"><img src="https://img.shields.io/badge/Email-priyanshusingh22340%40gmail.com-ea4335.svg?style=for-the-badge&logo=gmail&logoColor=white" alt="Email Priyanshu Singh" /></a>
  <a href="SUBMISSION.md"><img src="https://img.shields.io/badge/Institution-VIT_Bhopal_%C2%B7_23BCY10114-0f172a.svg?style=for-the-badge&logo=academia&logoColor=white" alt="VIT Bhopal University 23BCY10114" /></a>
</p>

</div>
