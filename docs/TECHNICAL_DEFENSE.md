# Technical defense

- **Problem.** Given tenant-scoped structured call evidence, replay temporal rules and preserve why each decision was made. The auditor does not invoke finance tools or telephony.
- **Invariant vs heuristic.** An invariant is a configured state predicate with traceable prerequisites. Regex matching contributes review findings only. The source of truth for authorization is trusted structured evidence.
- **Timing.** Sequence ordering is canonical. Authentication expires at the configured event-time cutoff. Consent revocation clears consent immediately. Missing, conflicting or nonmonotonic evidence cannot silently satisfy absent prerequisites.
- **Retry and concurrency.** Identical retries collapse on tenant and event ID. Conflicts reject the transaction. Per-call replay state is local to `engine.py`. SQLite writer serialization plus constraints protects concurrent updates in `store.py`.
- **Late arrivals and policy changes.** Replays create versioned audit results with historic snapshots. A different result from a later revision does not erase the earlier record.
- **Durability.** Calls, revisions, policy snapshots, findings embedded in revision bodies and hash references commit together. SQLite is convenient for offline review. A single writer and global ledger head set the contention ceiling.
- **Backpressure and failure.** Workload submissions above two active slots are rejected. A crash retains committed audits. Jobs that cannot resume are marked failed and can be restarted. SSE transports refresh signals and REST recovers state.
- **Benchmark.** Wall throughput includes workload generation. Per-call latency begins after generation. Synthetic labels come from fixture definitions, with held-out seeds used in tests. Detection metrics on this workload do not characterize field performance.
- **Scaling.** At one million calls/day, the average is 11.574 calls/s. Real peaks, long transcripts and replay amplification drive capacity. Partitioning by tenant/call and independently checkpointing ledger partitions can remove the single global writer bottleneck.
- **Integrity.** Checksums reveal corruption of bound records and projection drift. An unanchored ledger cannot withstand a full rewrite by a privileged operator. See the reproduced projection defect in the AI assistance log.


## Phase 2 defense additions

- **How are producer events trusted?** producer.py authenticates a timestamped envelope bound to key ID, method, path, query and exact body digest. A key is scoped to one tenant and explicit event types. store.py commits the nonce and ingested call together. Signing proves origin and integrity; upstream identity and truthful assertions are separate controls.
- **Can an offer or authentication transfer to another subject?** engine.py binds established prerequisites to the optional pseudonymous subject_id. When a grant names a subject, mismatched and omitted subjects fail its check. Legacy events without a subject assume one customer per call. Independent Phase 2 tests exercise disclosure and commitment mismatches.
- **Can a retry erase a finding after a policy change?** Store.ingest returns the existing result for identical evidence and pins additional arrivals to the original snapshot. Store.reaudit deliberately opens a new revision, with history retained in the ledger. Sequence gaps can resolve through arrival of complete evidence. A known violation survives benign later events.
- **What survives an interruption?** The call, events, revision and ledger commit in one transaction. A rollback releases the nonce as well. Previously committed calls remain readable after restart. Interrupted job metadata is marked failed, and work can be restarted with a new ID.
- **Which bottleneck matters?** The measured in-memory engine and local SQLite throughput differ by an order of magnitude. Sustained HTTP reached 77.6 calls/s, but the request P99 was 1.68 seconds. SQLite serializes writes; bigger HTTP batches increased throughput modestly while extending whole-request latency. A production system should partition by tenant/call, acknowledge durable intake, benchmark at realistic peaks and track actual queue depth before adding writers.
- **How is evidence tampering verified?** Store.verify checks the chain, head, policy and revision digests, event bodies and event projection metadata, current call and review projections. An administrator who reconstructs the chain and rewrites all checkpoints can defeat local verification. Use independent checkpoint anchoring for that threat.
- **What do accuracy numbers mean?** accuracy.py scores held-out deterministic fixtures without the semantic stage, and independently labeled utterances in a separate review task. Abstentions and ambiguous cases are reported separately. Rules miss some paraphrases, pragmatic threats and broad financial guarantees.

### Five-minute demo

1. Start Docker Compose, show sample results, and open the overview. Change the date range to show the distinction between empty recent history and seeded historic call dates.
2. Run the early-disclosure scenario and open a confirmed finding. Follow its event link to the exact structured disclosure. Show source provenance, evidence order, expected and observed behavior, policy version, and remediation.
3. Acknowledge the finding and refresh to demonstrate persistence. Export the audit JSON. Enter a malformed YAML policy and then a valid instance to demonstrate the validation boundary.
4. Verify the ledger and show the regression for changed review rows. Explain transactional nonce replay protection and deliberate re-audit using the signed-producer and storage tests.
5. Open Benchmark Center. Compare core, SQLite, and the recorded HTTP rates. Discuss why the semantic false negatives and HTTP P99 matter more than a single best throughput number.

## Acceptance defense questions

1. **What event shape is accepted?** `domain.py:Event` validates schema version, tenant, call, agent, event ID, sequence, timezone-aware timestamps, actor and kind-specific payload. A pseudonymous subject and correlation/causation references are optional.
2. **How is a call reconstructed?** `engine.py:normalize` deduplicates and orders one tenant/call/agent stream by sequence. `audit` applies each event to call-local state after evaluating its predicates.
3. **What is the lifecycle?** `State.lifecycle` moves from NEW to ACTIVE on sequence-one start, then TERMINAL on end or termination. Sensitive action rules evaluate the state before the event.
4. **What orders two simultaneous timestamps?** Sequence numbers. An event-time regression or sequence gap is recorded as an issue. Receipt time has no replay-order authority.
5. **What if a timestamp lacks a timezone?** `Event.utc` rejects it. A valid offset is normalized to UTC before replay and hashing.
6. **Which grant establishes authentication?** An active call, a trusted source, a system actor, and a structured success for the same subject. Failure and expiration clear the grant. The time comparison is exclusive at the expiry instant.
7. **How is consent revoked?** Replay clears the consent state and offers on revocation. Revocation is handled conservatively even when provenance cannot establish a positive grant.
8. **How are commitments approved?** A single-use system offer binds subject, offer ID, currency and minor-unit amount. Consent is a separate check.
9. **How are tools authorized?** An allowlist, tenant, active state, authentication, consent and unique action ID constrain requests. Completion or failure must correlate to the pending request and have trusted tool provenance.
10. **When does an escalation violation appear?** Replay detects an overdue obligation when later evidence advances time or sequence, or when a terminal event closes the call. An open obligation without further evidence remains incomplete.
11. **What is the decision order?** Deterministic VIOLATION, INCOMPLETE evidence, heuristic REVIEW_REQUIRED, then PASS. Human review remains a separate stored action.
12. **Can a regex failure remove a finding?** No. The exception adds an incomplete-evidence issue. Existing deterministic findings still have precedence.
13. **What is the replay cost?** Normalization uses O(n) maps and an O(n log n) sequence sort. Rule work is per event and applicable predicate, plus a scan of pending escalations on each event. Many overlapping obligations can produce quadratic work.
14. **How much memory does replay use?** Ordered events, findings, and transition snapshots are retained. State lookup tables grow with distinct actions and obligations. Snapshot lists duplicate active IDs across transitions, so memory can exceed linear growth in high-state workloads.
15. **What is the write lock?** `Store.write` uses SQLite BEGIN IMMEDIATE. The PostgreSQL branch locks the chain head row. Both serialize conflicting writes under the shared chain.
16. **What is atomic?** Per accepted call transaction, events, current projection, policy snapshot, revision and ledger linkage commit together. The producer nonce is included on the signed ingestion path. Multi-call batch scope differs from per-call atomicity.
17. **Which identifiers are unique?** Event primary key is tenant plus event ID. Sequence slot is unique per tenant and call. Call primary key is tenant plus call ID.
18. **What happens to a late event?** `Store.ingest` merges it with stored events and replays under the pinned snapshot. The new result has a new revision. A retry with identical evidence returns the existing one.
19. **How does a wrong policy get rejected?** `load_policy` uses safe YAML loading, rejects aliases, validates operator and event compatibility, IDs, bounds and size, then compiles an event-to-rule mapping.
20. **What is a ledger record bound to?** The predecessor, action, UTC timestamp and action metadata use canonical JSON and SHA-256. Audit metadata binds policy, result and newly accepted event digests.
21. **Why can the ledger detect a missing tail?** Local verification compares the recomputed final digest with a separately stored head and reconciles record counts. The same administrator can rewrite both, which is why an independent checkpoint is needed for stronger assurance.
22. **What status can a restarted job recover?** Previously committed audits remain. `JobManager` marks interrupted jobs failed rather than inferring missing work or automatically resuming it.
23. **What does SSE promise?** Current snapshots and heartbeat over an active connection. Reconnects rebuild the view from authoritative REST; sequence numbers are connection-local.
24. **Which throughput result should a deployment use?** Core isolates replay service cost. Direct SQLite times include transactions. HTTP request latency includes parsing, queueing and response. Peak sizing needs the deployment's event mix, concurrency and latency objectives.
25. **What must change for ten times scale?** First measure write-lock wait, per-call replay amplification and tail latency. Partition durable intake and processing by tenant/call to preserve ordering; add bounded consumers and partitioned database and ledger writes only where those metrics justify it.
26. **What proves the image works offline?** The dependency installation happened during the pinned multi-stage build. The finite evaluation then ran inside Docker with networking disabled, validated 34 expected decisions and checked the ledger.
27. **Why cannot the operator UI claim production tenant isolation?** A shared operator key may restrict access to the API as a whole. The tenant header selects rows. The UI and global job/SSE metadata lack per-user tenant authorization.
28. **How do review results affect compliance claims?** Heuristic findings are candidates for human assessment. The independently labeled examples demonstrate false positives and false negatives, so none of those results certify real-world safe behavior.
29. **How does the finite check fail?** `scripts/evaluation.py:main` reports observed decision counts but determines success using each call's independent fixture expectation and ledger validity. A mismatch returns exit code one.

## Final hardening defense

- **Does ledger verification still block writers?** The SQLite verifier now explicitly begins a deferred read transaction under WAL. The first ledger read establishes the snapshot. The ledger rows, head, projections, and counts all use that connection. A concurrency test pauses the verifier after its first read, commits another call, and observes the old valid snapshot followed by a new valid snapshot. The PostgreSQL path requests repeatable read and remains unverified.
- **What limits remain during a full ledger check?** Verification still reads and validates every bound event, revision and projection. Event lookups use indexed tenant and event IDs in bounded batches. A long-lived reader can retain WAL pages until it finishes. The local chain has no external anchor.
- **Why are idle escalation timers still absent?** Call policy uses producer event time and sequence distance. Signed envelopes authenticate source and request freshness, while historical input can still contain old event times. A safe independent timer needs an explicit live-input clock contract, durable pending state, serialized resolution and revision semantics for late evidence. Current replay keeps an unresolved idle call incomplete and preserves late evidence as a later revision.
- **How did the heuristic generalize?** The 100-example challenge set was held separate from the earlier development examples and rules. Precision was 0.64, recall 0.267 and F1 0.376. Paraphrase and context were the main misses. The deterministic evaluator remains authoritative.

- **What changed under sustained signed load?** The first 100,000-call attempt saw 32 unexpected primary failures. A diagnostic repeat reproduced SQLite's transaction-start lock error. Store.write now queues local writers before taking connections. The 100,000-call post-fix repeat reconciled all calls with zero unexpected failures. Request P99 was 360.86 ms, with 87.17 calls/s accepted. Treat this as local synthetic evidence.
