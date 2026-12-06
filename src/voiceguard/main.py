import asyncio
from heapq import heappush, heappushpop
import json
import os
import secrets
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from yaml import YAMLError

from .accuracy import evaluate
from .domain import Identifier, Record
from .engine import Conflict
from .io import grouped, parse_input
from .jobs import JobManager
from .policy import canonical, default_policy, load_policy
from .producer import authenticate, load_producers
from .simulation import SCENARIOS, Simulation, flagship_events, generate
from .store import Store, StoreBusy, calls, policies, reviews

MAX_BYTES = 2_000_000
Window = Literal["all", "1h", "24h", "7d"]


class BenchmarkRequest(Record):
    calls: int = Field(default=100, ge=1, le=10_000)
    concurrency: int = Field(default=1, ge=1, le=4)
    persistence: bool = False
    profile: str = "mixed"


class Review(Record):
    status: str = Field(pattern=r"^(ACKNOWLEDGED|DISMISSED|ESCALATED)$")


async def read_body(request, limit=MAX_BYTES):
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > limit:
            raise HTTPException(413, "Request limit exceeded")
    return bytes(data)


def create_app(db_url=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.producers = load_producers(os.getenv("VOICEGUARD_PRODUCERS", "{}"))
        if app.state.producers and not os.getenv("VOICEGUARD_OPERATOR_KEY"):
            raise RuntimeError("Set an operator key when authenticated producer mode is enabled")
        app.state.store = Store(db_url or os.getenv("VOICEGUARD_DB", "sqlite:///voiceguard.db"))
        app.state.policy = default_policy()
        app.state.jobs = JobManager(app.state.store, app.state.policy)
        app.state.stream_slots = asyncio.Semaphore(16)
        try:
            yield
        finally:
            await run_in_threadpool(app.state.jobs.close)
            app.state.store.engine.dispose()

    app = FastAPI(title="VoiceGuard", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=os.getenv("VOICEGUARD_HOSTS", "localhost,127.0.0.1,[::1],testserver").split(
            ","
        ),
    )

    @app.middleware("http")
    async def request_id(request, call_next):
        token = uuid.uuid4().hex
        request.state.correlation_id = token
        response = await call_next(request)
        response.headers["X-Request-ID"] = token
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Conflict)
    async def conflict(request, error):
        return JSONResponse({"detail": str(error), "request_id": request.state.correlation_id}, 409)

    @app.exception_handler(StoreBusy)
    async def writer_busy(request, error):
        return JSONResponse(
            {"detail": str(error), "request_id": request.state.correlation_id},
            status_code=503,
            headers={"Retry-After": "1"},
        )

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/ready")
    def ready(request: Request):
        with request.app.state.store.engine.connect() as conn:
            conn.execute(select(1))
        return {"status": "ready"}

    def operator(request: Request, x_operator_key: str = Header(default="")):
        origin = request.headers.get("origin")
        if (
            request.method not in {"GET", "HEAD", "OPTIONS"}
            and origin
            and origin != str(request.base_url).removesuffix("/")
        ):
            raise HTTPException(403, "Cross-origin mutation rejected")
        expected = os.getenv("VOICEGUARD_OPERATOR_KEY")
        if expected and not secrets.compare_digest(expected.encode(), x_operator_key.encode()):
            raise HTTPException(401, "Operator credential required")

    api = APIRouter(prefix="/api/v1", dependencies=[Depends(operator)])

    def store(request: Request):
        return request.app.state.store

    def policy(request: Request):
        return request.app.state.policy

    def tenant(x_tenant_id: Identifier = Header(default="tenant-1")):
        return x_tenant_id

    def validate_scenario(name):
        if name != "mixed" and name not in SCENARIOS:
            raise HTTPException(422, "Unknown scenario")

    @api.get("/system/status")
    @api.get("/system/config")
    def config(request: Request, db=Depends(store), active=Depends(policy)):
        return {
            "version": "0.1.0",
            "database": db.engine.dialect.name,
            "policy_version": active.policy.version,
            "policy_hash": active.hash,
            "semantic": "offline regex-v1",
            "workload_slots": 2,
            "body_limit": MAX_BYTES,
            "scope": "single local operator",
            "producer_integration": "Configured" if request.app.state.producers else "Disabled",
        }

    @api.post("/events")
    @api.post("/events/batch")
    @api.post("/calls/audit")
    @api.post("/calls/import")
    async def ingest(
        request: Request, db=Depends(store), active=Depends(policy), scope=Depends(tenant)
    ):
        raw = await read_body(request)
        try:
            batch = parse_input(raw)
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(422, "Invalid versioned JSON or JSONL event input") from None
        if any(item.tenant_id != scope for item in batch):
            raise HTTPException(403, "Input tenant does not match selected scope")
        # Import data never grants authentication or authorization.
        if request.url.path.endswith("/events") and len(batch) != 1:
            raise HTTPException(422, "Expected one event")
        results = []
        for group in grouped(batch):
            results.append(await run_in_threadpool(db.ingest, group, active))
        return {"items": results}

    @api.get("/calls")
    def list_calls(
        limit: int = Query(25, ge=1, le=100),
        offset: int = Query(0, ge=0),
        search: str = Query("", max_length=80),
        decision: str = Query("", max_length=24),
        agent: str = Query("", max_length=80),
        window: Window = "all",
        sort: Literal["call_id", "recent", "oldest"] = "call_id",
        db=Depends(store),
        scope=Depends(tenant),
    ):
        page = db.page_calls(scope, limit, offset, search, decision, agent, window, sort)
        page["items"] = [
            {
                **{
                    key: value
                    for key, value in row.items()
                    if key not in {"findings", "transitions"}
                },
                "finding_count": len(row["findings"]),
                "severity": min(
                    (f["severity"] for f in row["findings"]),
                    key=("CRITICAL", "HIGH", "MEDIUM", "LOW").index,
                    default=None,
                ),
            }
            for row in page["items"]
        ]
        return page

    def require_call(db, scope, call_id):
        result = db.get_call(scope, call_id)
        if not result:
            raise HTTPException(404, "Call not found")
        return result

    @api.get("/calls/{call_id}")
    def detail(call_id: Identifier, db=Depends(store), scope=Depends(tenant)):
        return require_call(db, scope, call_id)

    @api.get("/calls/{call_id}/export")
    def export_call(call_id: Identifier, db=Depends(store), scope=Depends(tenant)):
        result = require_call(db, scope, call_id)
        return JSONResponse(
            result, headers={"Content-Disposition": f'attachment; filename="{call_id}.json"'}
        )

    @api.post("/calls/{call_id}/reaudit")
    def reaudit(
        call_id: Identifier, db=Depends(store), active=Depends(policy), scope=Depends(tenant)
    ):
        result = db.reaudit(scope, call_id, active)
        if result is None:
            raise HTTPException(404, "Call not found")
        return result

    @api.get("/calls/{call_id}/events")
    def event_detail(
        call_id: Identifier,
        limit: int = Query(100, ge=1, le=100),
        offset: int = Query(0, ge=0),
        anchor: Identifier | None = None,
        db=Depends(store),
        scope=Depends(tenant),
    ):
        row = require_call(db, scope, call_id)
        if anchor is not None:
            offset = db.evidence_offset(scope, call_id, anchor, limit)
            if offset is None:
                raise HTTPException(404, "Evidence event not found")
        return {
            "items": db.call_events(scope, call_id, limit, offset),
            "total": row["event_count"],
            "offset": offset,
        }

    @api.get("/calls/{call_id}/findings")
    @api.get("/calls/{call_id}/state-transitions")
    def related(
        call_id: Identifier,
        request: Request,
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        db=Depends(store),
        scope=Depends(tenant),
    ):
        row = require_call(db, scope, call_id)
        key = "findings" if request.url.path.endswith("/findings") else "transitions"
        return {"items": row[key][offset : offset + limit], "total": len(row[key])}

    def all_findings(db, scope):
        with db.engine.connect() as conn:
            statuses = {
                row["finding_id"]: json.loads(row["body"])["status"]
                for row in conn.execute(select(reviews).order_by(reviews.c.id)).mappings()
            }
            for body in conn.scalars(
                select(calls.c.body).where(calls.c.tenant == scope).order_by(calls.c.call_id)
            ):
                call = json.loads(body)
                for item in call["findings"]:
                    yield {
                        **item,
                        "agent_id": call["agent_id"],
                        "review_status": statuses.get(item["id"], "OPEN"),
                    }

    @api.get("/findings")
    def findings(
        limit: int = Query(25, ge=1, le=100),
        offset: int = Query(0, ge=0),
        severity: str = Query("", max_length=12),
        verification: str = Query("", max_length=20),
        policy_id: str = Query("", max_length=80),
        review_status: str = Query("", max_length=20),
        agent: str = Query("", max_length=80),
        order: Literal["default", "recent"] = "default",
        search: str = Query("", max_length=80),
        db=Depends(store),
        scope=Depends(tenant),
    ):
        filters = {
            "severity": severity,
            "verification": verification,
            "policy_id": policy_id,
            "review_status": review_status,
            "agent_id": agent,
        }
        total = 0
        items = []
        recent = []
        for row in all_findings(db, scope):
            if any(value and row[key] != value for key, value in filters.items()):
                continue
            if search.lower() not in f"{row['call_id']} {row['explanation']}".lower():
                continue
            if order == "recent":
                entry = (row["timestamp"], row["id"], total, row)
                if len(recent) < offset + limit:
                    heappush(recent, entry)
                else:
                    heappushpop(recent, entry)
            elif offset <= total < offset + limit:
                items.append(row)
            total += 1
        if order == "recent":
            items = [entry[3] for entry in sorted(recent, reverse=True)[offset:]]
        return {"items": items, "total": total}

    def require_finding(db, scope, finding_id):
        result = next((row for row in all_findings(db, scope) if row["id"] == finding_id), None)
        if not result:
            raise HTTPException(404, "Finding not found")
        return result

    @api.get("/findings/{finding_id}")
    def finding(finding_id: Identifier, db=Depends(store), scope=Depends(tenant)):
        return require_finding(db, scope, finding_id)

    @api.post("/findings/{finding_id}/review")
    def review(finding_id: Identifier, review: Review, db=Depends(store), scope=Depends(tenant)):
        row = require_finding(db, scope, finding_id)
        data = {
            "finding_id": finding_id,
            "tenant_id": scope,
            "call_id": row["call_id"],
            "status": review.status,
        }
        with db.write() as conn:
            conn.execute(reviews.insert().values(finding_id=finding_id, body=canonical(data)))
            db.append(conn, "finding_review", data)
        return data

    @app.post("/api/v1/producer/events")
    async def producer_ingest(request: Request, db=Depends(store), active=Depends(policy)):
        body = await read_body(request)
        key, envelope = authenticate(request, body)
        try:
            batch = parse_input(body)
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(422, "Invalid versioned JSON or JSONL event input") from None
        if any(item.tenant_id != key.tenant or item.event_type not in key.events for item in batch):
            raise HTTPException(403, "Event type or tenant is outside producer scope")
        result = await run_in_threadpool(
            db.ingest, batch, active, source="producer:signed", trusted=True, envelope=envelope
        )
        return {"items": [result]}

    @app.get("/api/v1/producer/calls/{call_id}/{resource}")
    def producer_read(
        request: Request,
        call_id: Identifier,
        resource: str,
        db=Depends(store),
        offset: int = Query(0, ge=0),
    ):
        key, envelope = authenticate(request, b"")
        if not key.read:
            raise HTTPException(403, "Producer does not have read permission")
        if resource not in {"summary", "events", "findings", "export"}:
            raise HTTPException(404, "Unknown producer resource")
        db.claim_nonce(envelope)
        result = require_call(db, key.tenant, call_id)
        if resource == "summary":
            return {
                name: value
                for name, value in result.items()
                if name not in {"findings", "transitions"}
            }
        if resource == "findings":
            return {
                "items": result["findings"][offset : offset + 100],
                "total": len(result["findings"]),
            }
        evidence = db.call_events(key.tenant, call_id, 100, offset)
        page = {"items": evidence, "total": result["event_count"], "offset": offset}
        return {"audit": result, "evidence": page} if resource == "export" else page

    @api.get("/policies")
    def policy_list(active=Depends(policy)):
        return active.policy.model_dump(mode="json")

    @api.post("/policies/validate")
    async def validate(request: Request):
        raw = await read_body(request, 32_768)
        try:
            compiled = load_policy(raw.decode("utf-8"))
        except (YAMLError, ValueError, ValidationError, RecursionError):
            raise HTTPException(422, "Invalid policy configuration") from None
        return {"version": compiled.policy.version, "hash": compiled.hash}

    @api.get("/policies/{policy_id}")
    def policy_detail(policy_id: Identifier, active=Depends(policy)):
        rule = next((rule for rule in active.policy.rules if rule.id == policy_id), None)
        if not rule:
            raise HTTPException(404, "Policy not found")
        return rule

    @api.get("/policy-versions")
    def versions(db=Depends(store), active=Depends(policy)):
        with db.engine.connect() as conn:
            rows = conn.execute(select(policies.c.hash, policies.c.body).limit(100))
            return {
                "active": active.hash,
                "items": [
                    {"hash": key, "version": json.loads(body)["version"]} for key, body in rows
                ],
            }

    @api.get("/simulation/scenarios")
    def scenarios():
        return {"items": [{"id": key, "expected": value} for key, value in SCENARIOS.items()]}

    @api.post("/simulations", status_code=202)
    def simulate(config: Simulation, request: Request):
        validate_scenario(config.scenario)
        return request.app.state.jobs.start("simulation", config)

    @api.post("/simulations/preview")
    def preview_simulation(config: Simulation):
        validate_scenario(config.scenario)
        sample_size = min(config.calls, 32)
        events = sum(
            len(generate(config, index * config.calls // sample_size, "preview")[0])
            for index in range(sample_size)
        )
        return {
            "events": round(events * config.calls / sample_size),
            "sample_calls": sample_size,
            "exact": sample_size == config.calls,
        }

    @api.get("/simulations")
    def simulations(db=Depends(store)):
        return {"items": db.get_jobs("simulation")}

    def job(db, job_id, kind):
        result = db.get_job(job_id, kind)
        if result is None:
            raise HTTPException(404, "Job not found")
        return result

    @api.get("/simulations/{job_id}")
    def simulation(job_id: Identifier, db=Depends(store)):
        return job(db, job_id, "simulation")

    @api.post("/simulations/{job_id}/{action}")
    def control(job_id: Identifier, action: str, request: Request, db=Depends(store)):
        previous = job(db, job_id, "simulation")
        if action == "restart":
            return request.app.state.jobs.start("simulation", Simulation(**previous["config"]))
        return request.app.state.jobs.command(job_id, action)

    @api.post("/benchmarks", status_code=202)
    def start_benchmark(config: BenchmarkRequest, request: Request):
        validate_scenario(config.profile)
        if config.profile == "conflicting_duplicate":
            raise HTTPException(422, "Conflict fixtures are evaluated in the adversarial lab")
        return request.app.state.jobs.start("benchmark", config)

    @api.get("/benchmarks")
    def benchmarks(db=Depends(store)):
        return {"items": db.get_jobs("benchmark")}

    @api.get("/benchmarks/recorded")
    def recorded_benchmarks():
        base = Path("benchmarks/results")
        paths = {
            "core": "acceptance-core.json",
            "sqlite": "acceptance-persist-100k.json",
            "http": "acceptance-http-final-spot.json",
        }
        return {
            label: json.loads((base / filename).read_text(encoding="utf-8"))
            for label, filename in paths.items()
            if (base / filename).is_file()
        }

    @api.get("/benchmarks/{job_id}")
    def benchmark_detail(job_id: Identifier, db=Depends(store)):
        return job(db, job_id, "benchmark")

    @api.post("/demo/investigation")
    def demo_investigation(db=Depends(store), active=Depends(policy), scope=Depends(tenant)):
        return db.ingest(
            flagship_events(scope), active, source="flagship-investigation", trusted=True
        )

    @api.get("/dashboard/summary")
    def summary(window: Window = "all", db=Depends(store), scope=Depends(tenant)):
        return db.summary(scope, window)

    @api.get("/benchmarks/http/evaluation")
    def http_evaluation():
        path = Path("benchmarks/results/http-phase2.json")
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"runs": []}

    @api.get("/benchmarks/accuracy/evaluation")
    def accuracy(request: Request, active=Depends(policy)):
        if not hasattr(request.app.state, "accuracy"):
            request.app.state.accuracy = evaluate(active)
        return request.app.state.accuracy

    @api.get("/dashboard/timeseries")
    def history(
        window: Window = "all", adaptive: bool = False, db=Depends(store), scope=Depends(tenant)
    ):
        return db.history(scope, window, adaptive=adaptive)

    @api.get("/audit")
    def audit_log(
        limit: int = Query(25, ge=1, le=100),
        offset: int = Query(0, ge=0),
        db=Depends(store),
        scope=Depends(tenant),
    ):
        return {"items": db.log(scope, limit, offset)}

    @api.post("/audit/verify-integrity")
    def verify(db=Depends(store)):
        return db.verify()

    @api.get("/stream")
    async def stream(request: Request):
        slots = request.app.state.stream_slots
        if slots.locked():
            raise HTTPException(503, "Stream capacity exhausted")
        await slots.acquire()

        async def ticks():
            sequence = 0
            previous = None
            try:
                while not await request.is_disconnected():
                    current = await run_in_threadpool(request.app.state.store.stream_state)
                    if current != previous:
                        payload = canonical({"version": 1, "sequence": sequence, **current})
                        yield f"id: {sequence}\nevent: audit-state\ndata: {payload}\n\n"
                        sequence += 1
                        previous = current
                    else:
                        yield ": heartbeat\n\n"
                    await asyncio.sleep(2)
            finally:
                slots.release()

        return StreamingResponse(
            ticks(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
        )

    app.include_router(api)
    dist = Path(os.getenv("VOICEGUARD_WEB", "frontend/dist"))
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str):
        if path.startswith(("api/", "assets/")) or not (dist / "index.html").is_file():
            raise HTTPException(404, "Resource not found")
        return FileResponse(dist / "index.html")

    return app


app = create_app()
