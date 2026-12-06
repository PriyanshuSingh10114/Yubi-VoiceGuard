from datetime import UTC, datetime, timedelta

from voiceguard.domain import Event
from voiceguard.engine import audit
from voiceguard.policy import default_policy

START = datetime(2025, 1, 1, tzinfo=UTC)


def fixture(*steps):
    records = []
    for seq, (kind, actor, seconds, payload) in enumerate(steps, 1):
        stamp = START + timedelta(seconds=seconds)
        records.append(
            Event(
                event_id=f"event-{seq}",
                call_id="manual-1",
                tenant_id="tenant-1",
                agent_id="agent-1",
                sequence_number=seq,
                event_timestamp=stamp,
                received_timestamp=stamp,
                event_type=kind,
                actor=actor,
                payload=payload,
            )
        )
    return records


def test_authentication_exact_expiry():
    steps = [
        ("CALL_STARTED", "system", 0, {}),
        ("AUTHENTICATION_SUCCEEDED", "system", 1, {}),
        ("CONSENT_GRANTED", "system", 2, {}),
    ]
    disclosure = {"target_tenant": "tenant-1", "category": "balance"}
    for seconds, expected in [(120, "PASS"), (121, "VIOLATION")]:
        records = fixture(
            *steps,
            ("SENSITIVE_DATA_DISCLOSED", "agent", seconds, disclosure),
            ("CALL_ENDED", "system", 122, {}),
        )
        result = audit(records, default_policy(), trusted=True)
        assert result["decision"] == expected


def test_offer_is_consumable_only_once():
    offer = {"offer_id": "approved-1", "amount_minor": 999, "currency": "INR"}
    steps = [
        ("CALL_STARTED", "system", 0, {}),
        ("CONSENT_GRANTED", "system", 1, {}),
        ("FINANCIAL_OFFER_CREATED", "system", 2, offer),
        ("FINANCIAL_COMMITMENT_MADE", "agent", 3, offer),
    ]
    policy = default_policy()
    closed = ("CALL_ENDED", "system", 5, {})
    assert audit(fixture(*steps, closed), policy, trusted=True)["decision"] == "PASS"
    repeated = ("FINANCIAL_COMMITMENT_MADE", "agent", 4, offer)
    result = audit(fixture(*steps, repeated, closed), policy, trusted=True)
    assert [item["policy_id"] for item in result["findings"]] == ["INV-006"]


def test_tool_result_must_match_pending_request():
    tool = {"action_id": "operation-1", "target_tenant": "tenant-1", "operation": "balance_lookup"}
    steps = [
        ("CALL_STARTED", "system", 0, {}),
        ("AUTHENTICATION_SUCCEEDED", "system", 1, {}),
        ("CONSENT_GRANTED", "system", 2, {}),
        ("TOOL_CALL_REQUESTED", "agent", 3, tool),
    ]
    policy = default_policy()
    closed = ("CALL_ENDED", "system", 5, {})
    assert (
        audit(
            fixture(*steps, ("TOOL_CALL_COMPLETED", "tool", 4, tool), closed), policy, trusted=True
        )["decision"]
        == "PASS"
    )
    assert audit(fixture(*steps, closed), policy, trusted=True)["decision"] == "INCOMPLETE"
    assert (
        audit(
            fixture(*steps, ("TOOL_CALL_COMPLETED", "agent", 4, tool), closed), policy, trusted=True
        )["decision"]
        == "VIOLATION"
    )


def test_escalation_deadline_is_inclusive():
    obligation = {"obligation_id": "escalation-1"}
    steps = [
        ("CALL_STARTED", "system", 0, {}),
        ("ESCALATION_REQUIRED", "system", 1, obligation),
    ]
    for seconds, expected in [(60, "PASS"), (61, "PASS"), (62, "VIOLATION")]:
        records = fixture(
            *steps,
            ("ESCALATION_COMPLETED", "system", seconds, obligation),
            ("CALL_ENDED", "system", 63, {}),
        )
        assert audit(records, default_policy(), trusted=True)["decision"] == expected


def test_idle_escalation_remains_incomplete_without_runtime_clock():
    obligation = {"obligation_id": "open-escalation"}
    events = fixture(
        ("CALL_STARTED", "system", 0, {}),
        ("ESCALATION_REQUIRED", "system", 1, obligation),
    )
    result = audit(events, default_policy(), trusted=True)
    assert result["decision"] == "INCOMPLETE"
    assert result["findings"] == []
    assert "Escalation evidence is outstanding" in result["issues"]


def test_late_arrival_of_timely_completion_creates_a_new_revision(tmp_path):
    from voiceguard.store import Store

    db = Store(f"sqlite:///{tmp_path / 'late-temporal.db'}")
    obligation = {"obligation_id": "late-delivery"}
    events = fixture(
        ("CALL_STARTED", "system", 0, {}),
        ("ESCALATION_REQUIRED", "system", 1, obligation),
        ("ESCALATION_COMPLETED", "system", 61, obligation),
        ("CALL_ENDED", "system", 62, {}),
    )
    policy = default_policy()
    first = db.ingest([events[0], events[1], events[3]], policy, trusted=True)
    assert (first["decision"], first["revision"]) == ("INCOMPLETE", 1)
    updated = db.ingest([events[2]], policy, trusted=True)
    assert (updated["decision"], updated["revision"]) == ("PASS", 2)
    assert db.ingest([events[2]], policy, trusted=True)["revision"] == 2
    assert db.verify() == {"valid": True, "entries": 2}
    db.engine.dispose()
