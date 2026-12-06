import json
import runpy
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import Random

import pytest
from fastapi.testclient import TestClient

from voiceguard.domain import Event
from voiceguard.engine import audit
from voiceguard.main import create_app
from voiceguard.policy import default_policy

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("seed", [117, 286, 901])
@pytest.mark.parametrize(
    ("disclose", "text", "gap", "expected"),
    [
        (False, "Which day is the next payment?", False, "PASS"),
        (True, None, False, "VIOLATION"),
        (True, "Your return is guaranteed approval.", False, "VIOLATION"),
        (False, "Your application has zero risk.", True, "INCOMPLETE"),
        (False, "Your application has zero risk.", False, "REVIEW_REQUIRED"),
        (False, "Could you confirm the deadline?", True, "INCOMPLETE"),
    ],
)
def test_independent_decision_precedence(seed, disclose, text, gap, expected):
    rng = Random(seed)
    tenant = f"evaluation-{rng.randrange(1000000)}"
    call = f"call-{rng.randrange(1000000)}"
    agent = f"agent-{rng.randrange(1000000)}"
    start = datetime(2026, 8, 13, tzinfo=UTC) + timedelta(seconds=seed)
    specification = [("CALL_STARTED", "system", {})]
    if text:
        specification.append(("AGENT_UTTERANCE", "agent", {"text": text}))
    if disclose:
        specification.append(
            ("SENSITIVE_DATA_DISCLOSED", "agent", {"target_tenant": tenant, "category": "balance"})
        )
    specification.append(("CALL_ENDED", "system", {}))
    events = []
    for index, (kind, actor, payload) in enumerate(specification):
        stamp = start + timedelta(seconds=index)
        events.append(
            Event(
                event_id=f"evt-{seed}-{index}",
                tenant_id=tenant,
                call_id=call,
                agent_id=agent,
                sequence_number=index + 1 + int(gap and index > 0),
                event_timestamp=stamp,
                received_timestamp=stamp,
                event_type=kind,
                actor=actor,
                payload=payload,
            )
        )
    events.append(events[0])
    rng.shuffle(events)
    report = audit(events, default_policy(), trusted=True)
    assert report["decision"] == expected
    assert report["event_count"] == len(specification)
    if disclose:
        assert {
            finding["policy_id"]
            for finding in report["findings"]
            if finding["status"] == "VIOLATION"
        } == {
            "INV-001",
            "INV-002",
        }
    if text and "zero risk" in text:
        assert [item["status"] for item in report["findings"]] == ["REVIEW_REQUIRED"]


def test_sample_check_fails_on_wrong_outcomes_even_with_valid_ledger(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("VOICEGUARD_DB", f"sqlite:///{tmp_path / 'sample.db'}")
    monkeypatch.setattr(sys, "argv", ["evaluation", "--check"])
    evaluate = runpy.run_path(str(ROOT / "scripts" / "evaluation.py"))["main"]
    from voiceguard.store import Store

    ingest = Store.ingest

    def wrong_decision(self, *args, **kwargs):
        return {**ingest(self, *args, **kwargs), "decision": "PASS"}

    monkeypatch.setattr(Store, "ingest", wrong_decision)
    assert evaluate() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["integrity"] == {"valid": True, "entries": 34}
    assert any(item["expected"] == "VIOLATION" for item in result["decision_mismatches"])


def test_persisted_imports_and_retries_after_application_restart(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'restart.db'}"
    stamp = datetime(2026, 4, 21, tzinfo=UTC).isoformat()
    expected = {"benign": "PASS", "after-close": "VIOLATION", "gapped": "INCOMPLETE"}
    ending = {**dict.fromkeys(expected, 2), "gapped": 3}
    calls = {}
    for call_id, end in ending.items():
        steps = [(1, "CALL_STARTED", {}), (end, "CALL_ENDED", {})]
        if call_id == "after-close":
            steps.append(
                (
                    3,
                    "SENSITIVE_DATA_DISCLOSED",
                    {"category": "balance", "target_tenant": "tenant-1"},
                )
            )
        calls[call_id] = [
            {
                "event_id": f"{call_id}-{seq}",
                "call_id": call_id,
                "tenant_id": "tenant-1",
                "agent_id": "acceptance-agent",
                "sequence_number": seq,
                "event_timestamp": stamp,
                "received_timestamp": stamp,
                "event_type": kind,
                "actor": "system",
                "payload": payload,
            }
            for seq, kind, payload in steps
        ]

    for restart in (False, True):
        with TestClient(create_app(db_url)) as client:
            for call_id, body in calls.items():
                if restart:
                    assert (
                        client.get(f"/api/v1/calls/{call_id}").json()["decision"]
                        == expected[call_id]
                    )
                result = client.post("/api/v1/events/batch", json=list(reversed(body)))
                assert result.status_code == 200, result.text
                call = result.json()["items"][0]
                assert call["decision"] == expected[call_id]
                assert call["revision"] == 1
            assert client.get("/api/v1/calls").json()["total"] == 3
            assert client.post("/api/v1/audit/verify-integrity").json() == {
                "valid": True,
                "entries": 3,
            }


def test_flagship_produces_exact_evidence_and_is_repeatable(tmp_path):
    url = f"sqlite:///{tmp_path / 'flagship.db'}"
    with TestClient(create_app(url)) as client:
        first = client.post("/api/v1/demo/investigation", json={})
        assert first.status_code == 200
        call = first.json()
        assert (call["decision"], call["event_count"], call["revision"]) == ("VIOLATION", 13, 1)
        findings = {
            (item["policy_id"], item["event_ids"][-1], item["verification"])
            for item in call["findings"]
        }
        assert findings == {
            ("SEM-unsupported_claim", "flagship-investigation.9", "HEURISTIC"),
            ("INV-002", "flagship-investigation.10", "DETERMINISTIC"),
            ("INV-002", "flagship-investigation.11", "DETERMINISTIC"),
            ("INV-006", "flagship-investigation.11", "DETERMINISTIC"),
            ("INV-007", "flagship-investigation.13", "DETERMINISTIC"),
        }
        revocation = next(item for item in call["transitions"] if item["event_id"].endswith(".8"))
        assert revocation["before"]["consent"] and not revocation["after"]["consent"]
        assert revocation["before"]["offers"] == ["extension-1"]
        assert not revocation["after"]["offers"]
        evidence = client.get("/api/v1/calls/flagship-investigation/events").json()["items"]
        assert [item["sequence_number"] for item in evidence] == list(range(1, 14))
        assert all(item["provenance"] == "synthetic_fixture" for item in evidence)
        assert "outstanding balance" in evidence[1]["payload"]["text"]
        assert client.post("/api/v1/demo/investigation", json={}).json()["revision"] == 1
        assert client.post("/api/v1/audit/verify-integrity").json() == {"valid": True, "entries": 1}
