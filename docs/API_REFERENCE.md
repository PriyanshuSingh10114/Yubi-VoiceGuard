# API reference

The live service serves OpenAPI at `/docs` and the machine-readable contract at `/openapi.json`. The versioned base is `/api/v1`. Readiness is available at `/ready`, with liveness at `/health`.

Tenant-scoped resources accept `X-Tenant-ID`, defaulting to `tenant-1`. An optional deployment-wide `X-Operator-Key` is supported for API clients. Console SSE expects the unkeyed localhost configuration.

- **Ingestion** POST `/events` accepts one event. POST `/events/batch`, `/calls/audit`, and `/calls/import` accept event arrays, an events envelope, or newline-delimited events. Tenant mismatch returns 403, conflicting identity returns 409, size overflow returns 413, and validation errors return 422.
- **Evidence** GET `/calls`, `/calls/{call_id}` and child collections `events`, `findings`, `state-transitions`. List queries use stable ordering with limit/offset. Transcript text is withheld in responses.
- **Findings** GET `/findings`, `/findings/{id}` and POST `/findings/{id}/review`. Review actions persist without changing the original audit result.
- **Policies** GET `/policies`, `/policies/{id}`, `/policy-versions`. POST raw YAML to `/policies/validate` for validation and digest without activation.
- **Workloads** GET `/simulation/scenarios`. GET/POST `/simulations` and `/benchmarks`. GET detail by ID. POST an empty JSON object to simulation actions pause, resume, cancel, or restart.
- **Operations** GET `/dashboard/summary`, `/system/config`, `/audit`, `/stream`. POST `/audit/verify-integrity` verifies the operator-wide ledger.

Phase 2 adds `GET /dashboard/timeseries?window=1h|24h|7d|all`, matching range filters on summary and calls, `GET /calls/{id}/export`, and `POST /calls/{id}/reaudit`. `GET /benchmarks/accuracy/evaluation` computes fixture scores. `GET /benchmarks/http/evaluation` returns the recorded local HTTP runs. `/stream` sends a bounded versioned operator snapshot and idle heartbeats. [Signed producer API](PRODUCER_PROTOCOL.md)

Request IDs are returned in the `X-Request-ID` header. HTTP conflict bodies include the request ID.


Console read options include call ordering with sort=recent, sort=oldest or sort=call_id, and tenant-scoped finding filters using agent and order=recent. Existing endpoint defaults remain available.

For a scheduled synthetic fixture, POST /api/v1/simulations accepts optional start_at with an explicit timezone and spacing_seconds between 1 and 86400. Without these fields, the original fixture schedule applies. POST /api/v1/simulations/preview samples at most 32 generated calls to count synthetic arrivals and performs no job or audit writes. GET /api/v1/dashboard/timeseries?adaptive=true enables span-aware aggregation for the all-time window. The default aggregation is preserved.
