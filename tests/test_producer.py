import json
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient

from voiceguard.main import create_app
from voiceguard.producer import sign

SECRET = bytes(range(32))
CONFIGURED = [
    "CALL_STARTED",
    "AUTHENTICATION_SUCCEEDED",
    "CONSENT_GRANTED",
    "SENSITIVE_DATA_DISCLOSED",
    "CALL_ENDED",
]
PATH = "/api/v1/producer/events"


def payload(tenant, prefix):
    kinds = [
        ("CALL_STARTED", "system", {}),
        ("AUTHENTICATION_SUCCEEDED", "system", {}),
        ("CONSENT_GRANTED", "system", {}),
        ("SENSITIVE_DATA_DISCLOSED", "agent", {"target_tenant": tenant, "category": "balance"}),
        ("CALL_ENDED", "system", {}),
    ]
    return [
        dict(
            tenant_id=tenant,
            call_id="same-call",
            agent_id="agent-1",
            event_id=f"{prefix}-{index}",
            sequence_number=index,
            event_timestamp="2025-04-01T10:00:00Z",
            received_timestamp="2025-04-01T10:00:00Z",
            event_type=kind,
            actor=actor,
            payload=body,
        )
        for index, (kind, actor, body) in enumerate(kinds, 1)
    ]


def headers(body, key="a", method="POST", target=PATH, age=0):
    stamp = str(int(time.time()) - age)
    nonce = uuid4().hex
    return {
        "x-producer-key-id": key,
        "x-producer-timestamp": stamp,
        "x-producer-nonce": nonce,
        "x-producer-signature": sign(SECRET, key, stamp, nonce, method, target, body),
    }


def test_signed_ingestion_and_tenant_isolation(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICEGUARD_OPERATOR_KEY", "local-test-operator")
    monkeypatch.setenv(
        "VOICEGUARD_PRODUCERS",
        json.dumps(
            {
                key: {
                    "tenant": tenant,
                    "secret_hex": SECRET.hex(),
                    "events": CONFIGURED,
                    "read": True,
                }
                for key, tenant in [("a", "tenant-a"), ("b", "tenant-b"), ("c", "tenant-c")]
            }
        ),
    )
    app = create_app(f"sqlite:///{tmp_path / 'producer.db'}")
    with TestClient(app) as client:
        a = json.dumps(payload("tenant-a", "a")).encode()
        b = json.dumps(payload("tenant-b", "b")).encode()
        signed = headers(a)
        assert client.post(PATH, content=a).status_code == 401
        assert client.post(PATH, content=a, headers=headers(a, age=301)).status_code == 401
        assert (
            client.post(
                PATH, content=a, headers={**signed, "x-producer-signature": "0" * 64}
            ).status_code
            == 401
        )
        assert client.post(PATH, content=a + b" ", headers=signed).status_code == 401
        assert client.post(PATH, content=b, headers=headers(b)).status_code == 403
        fabricated = payload("tenant-a", "a")
        fabricated[-1]["event_type"] = "AUTHENTICATION_FAILED"
        forbidden = json.dumps(fabricated).encode()
        assert client.post(PATH, content=forbidden, headers=headers(forbidden)).status_code == 403
        assert (
            client.post(PATH, content=a, headers={**signed, "x-tenant-id": "tenant-b"}).status_code
            == 403
        )
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(
                pool.map(
                    lambda call: client.post(PATH, content=call[0], headers=call[1]),
                    [(a, signed), (b, headers(b, key="b"))],
                )
            )
        assert [r.json()["items"][0]["decision"] for r in responses] == ["PASS", "PASS"]
        assert client.post(PATH, content=a, headers=signed).status_code == 409
        assert client.post(PATH, content=a, headers=headers(a)).json()["items"][0]["revision"] == 1
        for resource in ["summary", "events", "findings", "export"]:
            path = "/api/v1/producer/calls/same-call/" + resource
            assert client.get(path, headers=headers(b"", "c", "GET", path)).status_code == 404
            response = client.get(path, headers=headers(b"", "a", "GET", path))
            assert response.status_code == 200
            assert "tenant-b" not in response.text
        assert client.get("/api/v1/calls/same-call", headers=signed).status_code == 401
        assert (
            client.post(
                "/api/v1/findings/example/review", headers=signed, json={"status": "ACKNOWLEDGED"}
            ).status_code
            == 401
        )
        operator = {"x-operator-key": "local-test-operator"}
        assert (
            client.post("/api/v1/audit/verify-integrity", headers=operator).json()["entries"] == 2
        )


def test_signed_ingest_reports_busy_and_preserves_nonce_for_retry(tmp_path, monkeypatch):
    import sqlite3

    from sqlalchemy import event

    file = tmp_path / "busy.db"
    monkeypatch.setenv("VOICEGUARD_OPERATOR_KEY", "test-operator")
    monkeypatch.setenv(
        "VOICEGUARD_PRODUCERS",
        json.dumps({"a": {"tenant": "tenant-a", "secret_hex": SECRET.hex(), "events": CONFIGURED}}),
    )
    app = create_app(f"sqlite:///{file}")
    body = json.dumps(payload("tenant-a", "busy")).encode()
    signature = headers(body)

    def short_timeout(connection, record, proxy):
        connection.execute("PRAGMA busy_timeout=30")

    with TestClient(app) as client:
        event.listen(app.state.store.engine, "checkout", short_timeout)
        external = sqlite3.connect(file)
        try:
            external.execute("BEGIN IMMEDIATE")
            response = client.post(PATH, content=body, headers=signature)
            assert response.status_code == 503
            assert response.headers["Retry-After"] == "1"
        finally:
            external.close()
        response = client.post(PATH, content=body, headers=signature)
        assert response.status_code == 200
        assert response.json()["items"][0]["revision"] == 1
