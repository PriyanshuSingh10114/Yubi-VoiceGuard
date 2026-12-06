from concurrent.futures import ThreadPoolExecutor
from time import monotonic, sleep

from fastapi.testclient import TestClient

from voiceguard.main import create_app
from voiceguard.policy import default_policy
from voiceguard.simulation import Simulation, generate
from voiceguard.store import Store, events


def url(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


def wait_for(client, job, status):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        row = client.get(f"/api/v1/simulations/{job}").json()
        if row["status"] == status:
            return row
        sleep(0.01)
    raise AssertionError(row)


def test_ingest_isolation_and_evidence(tmp_path):
    batch, _, _ = generate(Simulation(scenario="cross_tenant"), 0)
    body = [event.model_dump(mode="json") for event in batch]
    with TestClient(create_app(url(tmp_path))) as client:
        assert (
            client.post(
                "/api/v1/events/batch", json=body, headers={"X-Tenant-ID": "tenant-2"}
            ).status_code
            == 403
        )
        response = client.post("/api/v1/events/batch", json=body)
        assert response.status_code == 200, response.text
        row = response.json()["items"][0]
        assert row["decision"] == "VIOLATION"
        assert client.get("/api/v1/findings").json()["total"] == 1
        summary = client.get("/api/v1/dashboard/summary")
        assert summary.status_code == 200
        assert summary.json()["counts"] == {"VIOLATION": 1}
        assert summary.json()["p95_ms"] == row["elapsed_ms"]
        events_url = f"/api/v1/calls/{row['call_id']}/events"
        assert "[Transcript withheld]" in client.get(events_url).text
        assert client.get(events_url, headers={"X-Tenant-ID": "tenant-2"}).status_code == 404
        assert client.post("/api/v1/audit/verify-integrity").json()["valid"]
        assert client.post("/api/v1/events", content=b"x" * 2_000_001).status_code == 413


def test_jobs_pause_resume_cancel(tmp_path):
    with TestClient(create_app(url(tmp_path))) as client:
        response = client.post("/api/v1/simulations", json={"calls": 50, "delay_ms": 60})
        assert response.status_code == 202, response.text
        job = response.json()["id"]
        wait_for(client, job, "RUNNING")
        base = f"/api/v1/simulations/{job}"
        assert client.post(f"{base}/pause").json()["status"] == "PAUSING"
        paused = wait_for(client, job, "PAUSED")
        sleep(0.05)
        assert client.get(base).json()["processed"] == paused["processed"]
        assert client.post(f"{base}/resume").json()["status"] == "RUNNING"
        assert client.post(f"{base}/cancel").json()["status"] == "CANCELLING"
        assert wait_for(client, job, "CANCELLED")["processed"] < 50


def test_concurrency_retry_and_tamper(tmp_path):
    db = Store(url(tmp_path))
    policy = default_policy()
    failing = generate(Simulation(scenario="identity_isolation"), 0)[0]
    passing = generate(Simulation(scenario="authenticated_disclosure"), 1)[0]
    with ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(
            executor.map(
                lambda batch: db.ingest(batch, policy, trusted=True), [failing, passing] * 4
            )
        )
    assert [row["decision"] for row in rows] == ["VIOLATION", "PASS"] * 4
    assert {row["revision"] for row in rows} == {1}
    assert db.verify() == {"valid": True, "entries": 2}
    with db.write() as conn:
        conn.execute(
            events.update().where(events.c.event_id == failing[0].event_id).values(body="{}")
        )
    assert not db.verify()["valid"]
    db.engine.dispose()


def test_streaming_job_persists_one_revision_per_event(tmp_path):
    with TestClient(create_app(url(tmp_path))) as client:
        response = client.post(
            "/api/v1/simulations",
            json={
                "calls": 1,
                "scenario": "out_of_order",
                "streaming": True,
            },
        )
        job = wait_for(client, response.json()["id"], "COMPLETED")
        assert job["processed"] == 1
        page = client.get("/api/v1/calls").json()
        call = page["items"][0]
        assert call["decision"] == "PASS"
        assert call["revision"] == call["event_count"]
        assert client.post("/api/v1/audit/verify-integrity").json()["entries"] == call["revision"]


def test_console_ordering_and_agent_filter_preserve_tenant_scope(tmp_path):
    config = Simulation(scenario="cross_tenant", tenants=1)
    first = generate(config, 0, "z-first")[0]
    recent = generate(config, 1, "a-recent")[0]
    body = [event.model_dump(mode="json") for event in [*first, *recent]]
    with TestClient(create_app(url(tmp_path))) as client:
        assert client.post("/api/v1/events/batch", json=body).status_code == 200
        assert (
            client.get("/api/v1/calls?sort=recent&limit=1").json()["items"][0]["call_id"]
            == recent[0].call_id
        )
        assert (
            client.get("/api/v1/calls?sort=oldest&limit=1").json()["items"][0]["call_id"]
            == first[0].call_id
        )
        recent_findings = client.get("/api/v1/findings?order=recent&limit=1").json()
        assert recent_findings["items"][0]["call_id"] == recent[0].call_id
        scope = {"X-Tenant-ID": "tenant-2"}
        assert client.get("/api/v1/findings?order=recent", headers=scope).json()["total"] == 0
        filtered = client.get("/api/v1/findings?order=recent&agent=" + first[0].agent_id).json()
        assert {finding["call_id"] for finding in filtered["items"]} == {first[0].call_id}


def test_synthetic_schedule_and_adaptive_history(tmp_path):
    with TestClient(create_app(url(tmp_path))) as client:
        preview = client.post(
            "/api/v1/simulations/preview", json={"calls": 3, "scenario": "inquiry"}
        ).json()
        assert preview["exact"] and preview["sample_calls"] == 3 and preview["events"] > 0
        assert client.get("/api/v1/simulations").json()["items"] == []
        submitted = client.post(
            "/api/v1/simulations",
            json={
                "calls": 3,
                "tenants": 1,
                "scenario": "inquiry",
                "start_at": "2026-01-10T12:00:00+05:30",
                "spacing_seconds": 86400,
            },
        )
        assert submitted.status_code == 202, submitted.text
        wait_for(client, submitted.json()["id"], "COMPLETED")
        report = client.get("/api/v1/dashboard/timeseries?adaptive=true").json()
        assert report["interval"] == "day"
        assert [(item["bucket"], item["total"]) for item in report["buckets"]] == [
            ("2026-01-10", 1),
            ("2026-01-11", 1),
            ("2026-01-12", 1),
        ]
        assert client.get("/api/v1/dashboard/timeseries").json()["interval"] == "month"
        assert (
            client.post("/api/v1/simulations", json={"start_at": "2026-01-10T12:00:00"}).status_code
            == 422
        )
