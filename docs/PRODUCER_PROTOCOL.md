# Authenticated producer protocol

Standalone mode binds to loopback and permits the local operator to select a tenant. Enabling `VOICEGUARD_PRODUCERS` requires `VOICEGUARD_OPERATOR_KEY` and closes the standalone operator API. The protected operator role can administer all tenants. A producer key grants one tenant, an explicit event-type allowlist, and optional read permission. The browser console targets the standalone operator mode.

Supply `VOICEGUARD_PRODUCERS` as a JSON object keyed by key ID. Each entry has `tenant`, a random 32-byte `secret_hex` encoded as 64 lowercase hexadecimal characters, `events` as an array of allowed event types, and optional boolean `read`. Inject these settings through the process environment or a secret manager.

Send `X-Producer-Key-Id`, `X-Producer-Timestamp` (Unix seconds), `X-Producer-Nonce` (16–80 ASCII letters, digits, hyphens or underscores), and `X-Producer-Signature` (lowercase hexadecimal). Compute HMAC-SHA256 with the binary key over compact ASCII JSON for this array:

```text
["voiceguard-producer-v1", key_id, timestamp_as_string, nonce, HTTP_method,
 raw_path_and_query, lowercase_SHA256_hex_of_exact_HTTP_body]
```

The client signs the exact transported bytes. Sign GET requests using an empty body digest. JSON field order, whitespace, and query encoding must match the transported request. The optional tenant header is checked against the key binding, and each event's own tenant must match it. The service compares the HMAC in constant time, limits the timestamp skew to 300 seconds and commits a nonce alongside ingestion in the same SQLite transaction. A committed nonce returns 409 on replay. For a legitimate retry after an uncertain response, sign again with a fresh nonce and retain the original event IDs. Duplicate events return the previous audit. Distinct key IDs can overlap during rotation. Apply configuration changes by restarting the service and retire the old key after migration.

- POST `/api/v1/producer/events` accepts one tenant/call/agent group. A mixed call batch fails without a partial commit.
- GET `/api/v1/producer/calls/{call_id}/{resource}` accepts `summary`, `events`, `findings` and `export`. An optional signed `offset` pages events or findings. A missing or cross-tenant identifier returns 404.
- Producer credentials grant no operator review, simulation, configuration, verification or policy-validation rights.
- Public imports never establish authentication, consent, approved offers or tool provenance. Agent and customer utterances remain semantic input. Simulator records use their own internal trust domain. A call cannot switch between producer, simulator and import trust domains.

Signatures establish producer authenticity and request integrity. Event truth depends on the upstream producer, its controls and its key security. Deployments beyond loopback require TLS, independently scoped principals, key management, rate limits, monitoring and identity lifecycle controls. The current event schema binds authorization to a call and offer, and optionally to a pseudonymous `subject_id`. Disclosures, consent, offers and tool activity must match the subject of their prerequisites when declared. Legacy evidence with no subject assumes continuity within the call.

