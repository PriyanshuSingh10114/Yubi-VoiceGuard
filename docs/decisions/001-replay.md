# ADR 001 · Deterministic replay in a modular monolith
Use isolated call state and an immutable compiled policy for each replay. A rule engine gives reproducible decisions and direct evidence. A semantic classifier can request review but cannot change authorization. An external model would add cost, nondeterminism and an offline dependency.
Use SQLite WAL and short transactions for evaluation. A single writer is a throughput constraint. Move to PostgreSQL and a partitioned durable queue when measured contention justifies operational complexity.
Use at-least-once ingestion with database uniqueness. SSE supports one-way UI notifications with REST recovery. Consider bidirectional streams only if clients need to send commands over the connection.
Synthetic labels come from scenario construction, so the verifier cannot define its own ground truth.
