# Architecture

The HTTP service validates versioned events and runs each tenant/call audit in a transaction. The engine is independent of HTTP and SQL. It replays a canonical ordered sequence into call-scoped state using one compiled policy. SQLite serializes writes; database uniqueness protects event identity and sequence slots across threads.

```mermaid
flowchart LR
  A[JSON or JSONL] --> V[Validation]
  S[Trusted synthetic generator] --> V
  V --> R[Canonical replay]
  P[Compiled policy] --> R
  R --> D[Decision and evidence]
  D --> L[(Events, revisions and hash ledger)]
  L --> Q[REST API]
  Q --> U[Operations console]
  T[SSE refresh] --> U
```

Completed-call ingestion commits once per call. Streaming simulation delivers arrivals individually and writes a revision for every new event. An open call is incomplete unless a confirmed violation already exists. Late evidence creates another revision and can resolve uncertainty. Different calls in one import commit independently, so a later conflict can leave earlier groups committed and safe to retry.

A single service process owns simulation slots. Pause and cancellation take effect at call boundaries. Graceful shutdown cancels simulation work and lets bounded benchmark work finish. On restarted service initialization, old active jobs in the recent job list are marked failed. Recovery is explicit restart with a new job ID. There is no distributed worker lease.

SSE sends bounded refresh notifications every two seconds. REST is authoritative after reconnect. Job state is persisted every five calls and on transitions. SQLite WAL permits readers during writes, but replay and global ledger updates occupy one writer. A production design could partition a durable queue by tenant/call, batch data writes in PostgreSQL, partition the ledger and anchor checkpoints externally. Validate each change under realistic burst traffic.

