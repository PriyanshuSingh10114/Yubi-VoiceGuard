# Policy and invariant traceability

The sequence starts at 1. Sequence number is canonical and timestamps must be nondecreasing in that order. Identical retries ignore receipt timestamp for identity comparison. Conflicting IDs or sequence numbers are rejected. Missing sequences and time regressions make prerequisite absence indeterminate. Explicit cross-tenant targets and terminal-state violations can coexist with incomplete evidence.

| Invariant | Precise check | Automated evidence |
| --- | --- | --- |
| INV-001 | A disclosure needs trusted system authentication. At the exact expiry instant it is invalid. Failed or expired authentication clears the state. | `test_scenario_ground_truth`, `test_forged_authentication_never_authorizes_disclosure` |
| INV-002 | Restricted operation checks consent before applying the event. Revocation clears consent immediately. | Missing, revoked and authenticated disclosure scenarios |
| INV-003 | The target tenant equals the call tenant. Queries constrain the selected tenant. | `test_ingest_isolation_and_evidence` |
| INV-004 | Requests need current authentication, consent, active lifecycle, allowed operation, same tenant and unused action ID. Results need a matching pending request and trusted tool provenance. | Unauthorized-tool scenario; replay and idempotency tests |
| INV-005 | A replayed tenant/event ID with the same semantic contents has one logical effect. Same sequence with a different event is a conflict. | `test_duplicate_permutation_replay`, `test_concurrency_retry_and_tamper` |
| INV-006 | A commitment consumes a matching one-use system offer including ID, amount and currency. Consent is checked independently. | Unapproved-commitment scenario |
| INV-007 | An open escalation must have trusted completion no later than both configured bounds and before or at closure. Open evidence creates an incomplete outcome. | Missing-escalation and missing-sequence scenarios |
| INV-008 | Financial actions require active lifecycle. Terminal state never transitions to active. | After-termination scenario |
| INV-009 | Within a revision, confirmed findings dominate heuristics and incomplete evidence. Revisions retain historic evidence. | `test_unicode_and_confirmed_precedence` |
| INV-010 | Findings include stable IDs, event references, policy identity, evaluator, severity, explanation, expected/observed data and remediation. | `test_scenario_ground_truth`, integration tamper checks |
| INV-011 | Replay allocates independent state and transactions serialize conflicting writes. | `test_concurrency_retry_and_tamper` |
| INV-012 | One policy snapshot is used for a replay and its digest is stored with the outcome. | Scenario evidence checks and integrity tests |

Default assumptions are engineering examples. Policies use a fixed operator allowlist and may vary event applicability, severity and the timing bounds. INV-005, INV-007, INV-009 through INV-012 are structural behavior. Ordinary ingestion replays under the pinned call policy. Explicit re-audit adopts the active policy and retains previous revisions. The complete positive, negative, boundary and adversarial cross-product for this table is pending.

