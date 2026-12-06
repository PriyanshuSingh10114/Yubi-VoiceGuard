import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from threading import Event as ThreadEvent

import pytest
from sqlalchemy import select

from voiceguard.domain import Event
from voiceguard.engine import Conflict, audit
from voiceguard.jobs import JobManager
from voiceguard.policy import CompiledPolicy, default_policy
from voiceguard.store import Store, events, ledger, policies, reviews


def manual_call(call_id, now, *, violation=False, end=True):
    records = [
        ("CALL_STARTED", "system", {}),
        ("CONSENT_GRANTED", "system", {}),
        ("AUTHENTICATION_SUCCEEDED", "system", {}),
        (
            "SENSITIVE_DATA_DISCLOSED",
            "agent",
            {"target_tenant": "outside" if violation else "tenant-1", "category": "balance"},
        ),
    ]
    if end:
        records.append(("CALL_ENDED", "system", {}))
    return [
        Event(
            event_id=f"{call_id}-{index}",
            call_id=call_id,
            agent_id="agent-1",
            sequence_number=index,
            event_type=kind,
            actor=actor,
            payload=payload,
            tenant_id="tenant-1",
            event_timestamp=now,
            received_timestamp=now,
        )
        for index, (kind, actor, payload) in enumerate(records, 1)
    ]


def test_pinned_policy_duplicate_late_and_explicit_reaudit(tmp_path):
    db = Store(f"sqlite:///{tmp_path / 'pin.db'}")
    stamp = datetime(2025, 1, 1, tzinfo=UTC)
    active = default_policy()
    replacement = CompiledPolicy(
        active.policy.model_copy(update={"version": "phase2", "rules": ()})
    )
    records = manual_call("pin", stamp, violation=True)
    first = db.ingest(records[:-1], active, trusted=True)
    assert first["decision"] == "VIOLATION"
    assert db.ingest(records[:-1], replacement, trusted=True) == first
    result = db.ingest(records[-1:], replacement, trusted=True)
    assert result["decision"] == "VIOLATION"
    assert result["policy_hash"] == first["policy_hash"]
    corrected = db.reaudit("tenant-1", "pin", replacement)
    assert corrected["policy_version"] == "phase2"
    assert corrected["decision"] == "PASS"
    assert db.verify() == {"valid": True, "entries": 3}


def test_partial_ingestion_rollback_including_nonce(tmp_path, monkeypatch):
    db = Store(f"sqlite:///{tmp_path / 'rollback.db'}")
    records = manual_call("rollback", datetime(2026, 1, 1, tzinfo=UTC))
    original = db.append

    def fail(*_):
        raise RuntimeError("injected storage failure")

    monkeypatch.setattr(db, "append", fail)
    nonce = ("key-a", "failing-request-0001", 1000, 700)
    with pytest.raises(RuntimeError):
        db.ingest(records, default_policy(), trusted=True, envelope=nonce)
    assert db.get_call("tenant-1", "rollback") is None
    with db.engine.connect() as conn:
        assert conn.execute(select(events)).all() == []
    monkeypatch.setattr(db, "append", original)
    assert db.ingest(records, default_policy(), trusted=True, envelope=nonce)["decision"] == "PASS"
    with pytest.raises(Conflict):
        db.ingest(records, default_policy(), trusted=True, envelope=nonce)
    assert Store(f"sqlite:///{tmp_path / 'rollback.db'}").verify()["entries"] == 1


def test_dashboard_buckets_and_multiple_findings(tmp_path):
    db = Store(f"sqlite:///{tmp_path / 'history.db'}")
    now = datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert len(db.history("tenant-1", "1h", now)["buckets"]) == 61
    assert db.history("tenant-1", "all", now)["buckets"] == []
    policy = default_policy()
    violation = manual_call("violating", now - timedelta(hours=1), violation=True)
    violation.pop(2)
    violation = [
        item.model_copy(update={"sequence_number": index})
        for index, item in enumerate(violation, 1)
    ]
    assert len(db.ingest(violation, policy, trusted=True)["findings"]) == 2
    db.ingest(manual_call("old", now - timedelta(hours=1, seconds=1)), policy, trusted=True)
    local = now.astimezone(timezone(timedelta(hours=5, minutes=30)))
    db.ingest(manual_call("unfinished", local, end=False), policy, trusted=True)
    history = db.history("tenant-1", "1h", now)
    assert sum(item["total"] for item in history["buckets"]) == 2
    assert history["buckets"][0]["counts"] == {"VIOLATION": 1}
    assert history["buckets"][-1]["counts"] == {"INCOMPLETE": 1}


def test_evaluator_failure_preserves_deterministic_violation(monkeypatch):
    records = manual_call("semantic-error", datetime(2026, 1, 1, tzinfo=UTC), violation=True)
    record = records[-1].model_dump()
    records.append(
        Event.model_validate(
            {
                **record,
                "event_id": "next",
                "sequence_number": 6,
                "event_type": "AGENT_UTTERANCE",
                "payload": {"text": "Hi"},
            }
        )
    )

    def fail(_):
        raise RuntimeError("synthetic evaluator failure")

    monkeypatch.setattr("voiceguard.engine.semantic_matches", fail)
    result = audit(records, default_policy(), trusted=True)
    assert result["decision"] == "VIOLATION"
    assert "Semantic evaluator failed" in result["issues"]


@pytest.mark.parametrize(
    "target", ["review", "middle", "tail", "event", "duplicate", "reorder", "policy"]
)
def test_ledger_corruption_detections(tmp_path, target):
    db = Store(f"sqlite:///{tmp_path / 'ledger.db'}")
    result = db.ingest(
        manual_call("evidence", datetime(2026, 1, 1, tzinfo=UTC), violation=True),
        default_policy(),
        trusted=True,
    )
    review = {
        "finding_id": result["findings"][0]["id"],
        "tenant_id": "tenant-1",
        "status": "ACKNOWLEDGED",
    }
    with db.write() as conn:
        conn.execute(
            reviews.insert().values(finding_id=review["finding_id"], body=json.dumps(review))
        )
        db.append(conn, "finding_review", review)
        db.append(conn, "test_checkpoint", {})
    assert db.verify()["valid"]
    with db.write() as conn:
        if target == "review":
            conn.execute(
                reviews.update().values(body=json.dumps({**review, "status": "DISMISSED"}))
            )
        elif target in {"middle", "tail"}:
            conn.execute(ledger.delete().where(ledger.c.id == (2 if target == "middle" else 3)))
        elif target == "policy":
            conn.execute(policies.update().values(body="{}"))
        elif target == "duplicate":
            original = conn.execute(select(ledger).where(ledger.c.id == 3)).one()
            conn.execute(
                ledger.insert().values(
                    body=original.body, previous=original.previous, hash=original.hash
                )
            )
        elif target == "reorder":
            conn.execute(ledger.update().where(ledger.c.id == 2).values(id=4))
        else:
            conn.execute(events.update().values(body="{}"))
    assert not db.verify()["valid"]


def test_wal_read_and_write_during_held_transaction(tmp_path):
    db = Store(f"sqlite:///{tmp_path / 'contended.db'}")
    policy = default_policy()
    time = datetime(2026, 1, 1, tzinfo=UTC)
    db.ingest(manual_call("first", time), policy, trusted=True)
    trying = ThreadEvent()

    def writer():
        trying.set()
        return db.ingest(manual_call("second", time), policy, trusted=True)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with db.write():
            future = pool.submit(writer)
            assert trying.wait(timeout=2)
            assert db.get_call("tenant-1", "first")["decision"] == "PASS"
            assert not future.done()
        assert future.result(timeout=4)["decision"] == "PASS"
    assert db.verify()["entries"] == 2


def test_interrupted_job_after_restart_keeps_committed_calls(tmp_path):
    url = f"sqlite:///{tmp_path / 'interrupted.db'}"
    db = Store(url)
    db.ingest(
        manual_call("previously-committed", datetime(2026, 1, 1, tzinfo=UTC)),
        default_policy(),
        trusted=True,
    )
    db.put_job(
        {"id": "interrupted", "kind": "simulation", "status": "RUNNING", "processed": 1, "total": 6}
    )
    db.engine.dispose()
    reopened = Store(url)
    manager = JobManager(reopened, default_policy())
    try:
        record = reopened.get_job("interrupted", "simulation")
        assert (record["status"], record["processed"]) == ("FAILED", 1)
        assert reopened.verify()["entries"] == 1
    finally:
        manager.close()
        reopened.engine.dispose()


def test_verified_subject_cannot_authorize_another_customer():
    records = manual_call("subject", datetime(2026, 1, 1, tzinfo=UTC))
    records = [record.model_copy(update={"subject_id": "customer-a"}) for record in records]
    policy = default_policy()
    assert audit(records, policy, trusted=True)["decision"] == "PASS"
    records[3] = records[3].model_copy(update={"subject_id": "customer-b"})
    result = audit(records, policy, trusted=True)
    assert {finding["policy_id"] for finding in result["findings"]} == {"INV-001", "INV-002"}


def test_offer_subject_mismatch_is_a_confirmed_violation():
    records = manual_call("offer-subject", datetime(2026, 1, 1, tzinfo=UTC))
    base = records[0].model_dump()
    offer = {"offer_id": "approved", "amount_minor": 500, "currency": "INR"}
    records[1] = records[1].model_copy(update={"subject_id": "customer-b"})
    records[2] = Event.model_validate(
        {
            **base,
            "sequence_number": 3,
            "event_id": "approval",
            "event_type": "FINANCIAL_OFFER_CREATED",
            "subject_id": "customer-a",
            "payload": offer,
        }
    )
    records[3] = Event.model_validate(
        {
            **base,
            "sequence_number": 4,
            "event_id": "commitment",
            "event_type": "FINANCIAL_COMMITMENT_MADE",
            "actor": "agent",
            "subject_id": "customer-b",
            "payload": offer,
        }
    )
    assert [
        finding["policy_id"]
        for finding in audit(records, default_policy(), trusted=True)["findings"]
    ] == ["INV-006"]


def test_integrity_snapshot_allows_concurrent_ingestion(tmp_path):
    from sqlalchemy import event

    db = Store(f"sqlite:///{tmp_path / 'snapshot.db'}")
    policy = default_policy()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    db.ingest(manual_call("before-snapshot", now), policy, trusted=True)
    opened = ThreadEvent()
    release = ThreadEvent()

    def hold_snapshot(conn, cursor, statement, parameters, context, executemany):
        if "FROM audit_log ORDER BY audit_log.id" in statement and not opened.is_set():
            opened.set()
            assert release.wait(timeout=8)

    event.listen(db.engine, "after_cursor_execute", hold_snapshot)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            verification = pool.submit(db.verify)
            try:
                assert opened.wait(timeout=5)
                writer = pool.submit(
                    db.ingest, manual_call("during-snapshot", now), policy, trusted=True
                )
                assert writer.result(timeout=4)["decision"] == "PASS"
                assert not verification.done()
            finally:
                release.set()
            assert verification.result(timeout=5) == {"valid": True, "entries": 1}
        assert db.verify() == {"valid": True, "entries": 2}
    finally:
        event.remove(db.engine, "after_cursor_execute", hold_snapshot)
        db.engine.dispose()
