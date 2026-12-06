import json
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from sqlite3 import SQLITE_BUSY, SQLITE_LOCKED
from threading import Lock
from time import perf_counter

from sqlalchemy import (
    JSON,
    Column,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    cast,
    create_engine,
    event as db_event,
    func,
    select,
    type_coerce,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import OperationalError

from .domain import Event
from .engine import Conflict, audit, fingerprint, normalize
from .policy import CompiledPolicy, Policy, canonical, digest

metadata = MetaData()
head = Table(
    "chain_head",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("last_hash", String(64), nullable=False),
)
ledger = Table(
    "audit_log",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("body", Text, nullable=False),
    Column("previous", String(64), nullable=False),
    Column("hash", String(64), nullable=False),
)
events = Table(
    "events",
    metadata,
    Column("tenant", String(80), primary_key=True),
    Column("event_id", String(80), primary_key=True),
    Column("call_id", String(80), nullable=False, index=True),
    Column("sequence", Integer, nullable=False),
    Column("fingerprint", String(64), nullable=False),
    Column("body", Text, nullable=False),
    UniqueConstraint("tenant", "call_id", "sequence"),
)
policies = Table(
    "policy_snapshots",
    metadata,
    Column("hash", String(64), primary_key=True),
    Column("body", Text, nullable=False),
)
revisions = Table(
    "audit_revisions",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("tenant", String(80), nullable=False),
    Column("call_id", String(80), nullable=False, index=True),
    Column("body", Text, nullable=False),
)
calls = Table(
    "calls",
    metadata,
    Column("tenant", String(80), primary_key=True),
    Column("call_id", String(80), primary_key=True),
    Column("agent", String(80), nullable=False, index=True),
    Column("decision", String(24), nullable=False, index=True),
    Column("source", String(80), nullable=False),
    Column("trusted", Integer, nullable=False),
    Column("elapsed_ms", Float, nullable=False),
    Column("body", Text, nullable=False),
)
jobs = Table(
    "jobs",
    metadata,
    Column("id", String(40), primary_key=True),
    Column("kind", String(16), nullable=False, index=True),
    Column("body", Text, nullable=False),
)
reviews = Table(
    "reviews",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("finding_id", String(64), nullable=False, index=True),
    Column("body", Text, nullable=False),
)
producer_nonces = Table(
    "producer_nonces",
    metadata,
    Column("key_id", String(80), primary_key=True),
    Column("nonce", String(80), primary_key=True),
    Column("expires", Integer, index=True),
)
GENESIS = "0" * 64


class StoreBusy(RuntimeError):
    pass


class Store:
    def __init__(self, url):
        self.engine = create_engine(url, pool_size=5, max_overflow=0, pool_timeout=5)
        self.sqlite = self.engine.dialect.name == "sqlite"
        self._writer = Lock()
        if self.sqlite:

            @db_event.listens_for(self.engine, "connect")
            def pragmas(connection, _):
                connection.execute("PRAGMA busy_timeout=5000")
                connection.execute("PRAGMA journal_mode=WAL")

        metadata.create_all(self.engine)
        insert = sqlite_insert if self.sqlite else pg_insert
        self.insert = insert
        with self.engine.begin() as conn:
            conn.execute(insert(head).values(id=1, last_hash=GENESIS).on_conflict_do_nothing())

    @contextmanager
    def write(self):
        if not self.sqlite:
            with self.engine.begin() as conn:
                conn.execute(select(head).where(head.c.id == 1).with_for_update())
                yield conn
            return

        # Wait before taking a pooled connection. SQLite still serializes external writers.
        if not self._writer.acquire(timeout=5):
            raise StoreBusy("Database write queue timed out")
        try:
            with self.engine.begin() as conn:
                try:
                    conn.exec_driver_sql("BEGIN IMMEDIATE")
                except OperationalError as error:
                    code = getattr(error.orig, "sqlite_errorcode", 0)
                    if code & 0xFF in {SQLITE_BUSY, SQLITE_LOCKED}:
                        raise StoreBusy("Database writer is busy") from error
                    raise
                yield conn
        finally:
            self._writer.release()

    @staticmethod
    def append(conn, action, data):
        previous = conn.scalar(select(head.c.last_hash).where(head.c.id == 1))
        body = {"action": action, "timestamp": datetime.now(UTC).isoformat(), "data": data}
        checksum = digest([previous, body])
        conn.execute(ledger.insert().values(body=canonical(body), previous=previous, hash=checksum))
        conn.execute(head.update().where(head.c.id == 1).values(last_hash=checksum))

    def claim_nonce(self, envelope, conn=None):
        if conn is None:
            with self.write() as transaction:
                self.claim_nonce(envelope, transaction)
            return
        key_id, nonce, expires, now = envelope
        conn.execute(producer_nonces.delete().where(producer_nonces.c.expires < now))
        inserted = conn.execute(
            self.insert(producer_nonces)
            .values(key_id=key_id, nonce=nonce, expires=expires)
            .on_conflict_do_nothing()
        )
        if not inserted.rowcount:
            raise Conflict("Producer request already accepted")

    def ingest(
        self, batch, policy, *, source="import", trusted=False, envelope=None, reaudit=False
    ):
        began = perf_counter()
        batch = normalize(batch)
        tenant, call = batch[0].tenant_id, batch[0].call_id
        current_key = (calls.c.tenant == tenant, calls.c.call_id == call)
        with self.write() as conn:
            if envelope is not None:
                self.claim_nonce(envelope, conn)
            current = conn.execute(select(calls).where(*current_key)).mappings().first()
            if current and (
                bool(current["trusted"]) != trusted
                or current["source"].startswith("producer:") != source.startswith("producer:")
            ):
                raise Conflict("cannot combine different trust domains")
            originals = (
                conn.execute(
                    select(events).where(events.c.tenant == tenant, events.c.call_id == call)
                )
                .mappings()
                .all()
            )
            known = {row["event_id"]: row for row in originals}
            additions = []
            for item in batch:
                original = known.get(item.event_id)
                if original:
                    if original["fingerprint"] != fingerprint(item):
                        raise Conflict("conflicting event identity")
                    continue
                collision = conn.scalar(
                    select(events.c.event_id).where(
                        events.c.tenant == tenant, events.c.event_id == item.event_id
                    )
                )
                if collision:
                    raise Conflict("event identity already belongs to another call")
                additions.append(item)
            previous = json.loads(current["body"]) if current else None
            if previous and not reaudit:
                if not additions:
                    return previous
                if previous["policy_hash"] != policy.hash:
                    snapshot = conn.scalar(
                        select(policies.c.body).where(policies.c.hash == previous["policy_hash"])
                    )
                    policy = CompiledPolicy(Policy.model_validate_json(snapshot))
            combined = [Event.model_validate_json(row["body"]) for row in originals] + additions
            result = audit(combined, policy, trusted=trusted)
            conn.execute(
                self.insert(policies)
                .values(hash=policy.hash, body=canonical(policy.policy.model_dump(mode="json")))
                .on_conflict_do_nothing()
            )
            if additions:
                conn.execute(
                    events.insert(),
                    [
                        {
                            "tenant": tenant,
                            "call_id": call,
                            "event_id": item.event_id,
                            "sequence": item.sequence_number,
                            "fingerprint": fingerprint(item),
                            "body": canonical(item.model_dump(mode="json")),
                        }
                        for item in additions
                    ],
                )
            result["source"] = current["source"] if current else source
            result["trusted"] = trusted
            result["revision"] = 1 if not current else json.loads(current["body"])["revision"] + 1
            result["elapsed_ms"] = (perf_counter() - began) * 1000
            body = canonical(result)
            revision_id = conn.execute(
                revisions.insert()
                .values(tenant=tenant, call_id=call, body=body)
                .returning(revisions.c.id)
            ).scalar_one()
            update = self.insert(calls).values(
                tenant=tenant,
                call_id=call,
                agent=result["agent_id"],
                source=result["source"],
                trusted=int(trusted),
                decision=result["decision"],
                elapsed_ms=result["elapsed_ms"],
                body=body,
            )
            conn.execute(
                update.on_conflict_do_update(
                    index_elements=[calls.c.tenant, calls.c.call_id],
                    set_={
                        key: getattr(update.excluded, key)
                        for key in ("decision", "elapsed_ms", "body")
                    },
                )
            )
            self.append(
                conn,
                "audit_revision",
                {
                    "tenant_id": tenant,
                    "call_id": call,
                    "revision_id": revision_id,
                    "policy_hash": policy.hash,
                    "result_hash": digest(result),
                    **({"explicit_reaudit": True} if reaudit else {}),
                    **({"producer_key_id": envelope[0]} if envelope else {}),
                    "events": {
                        item.event_id: digest(item.model_dump(mode="json")) for item in additions
                    },
                },
            )
        return result

    def call_window(self, window, now=None):
        now = (now or datetime.now(UTC)).astimezone(UTC)
        intervals = {"1h": timedelta(hours=1), "24h": timedelta(days=1), "7d": timedelta(days=7)}
        # SQLite's JSON_EXTRACT acts on text. PostgreSQL requires a JSON cast.
        body = type_coerce(calls.c.body, JSON) if self.sqlite else cast(calls.c.body, JSON)
        stamp = body["started_at"].as_string()
        start = now - intervals[window] if window in intervals else None
        conditions = [stamp >= start.isoformat(), stamp <= now.isoformat()] if start else []
        return stamp, conditions, start, now

    def history(self, tenant, window, now=None, *, adaptive=False):
        stamp, conditions, start, now = self.call_window(window, now)
        width = {"1h": 16, "24h": 13, "7d": 10, "all": 7}[window]
        first_day = last_day = None
        with self.engine.connect() as conn:
            if adaptive and window == "all":
                first, last = conn.execute(
                    select(func.min(stamp), func.max(stamp)).where(calls.c.tenant == tenant)
                ).one()
                if first and last:
                    earliest = datetime.fromisoformat(first).date()
                    latest = datetime.fromisoformat(last).date()
                    if (latest - earliest).days <= 31:
                        width = 10
                        first_day, last_day = earliest, latest
            bucket = func.substr(stamp, 1, width)
            rows = conn.execute(
                select(bucket, calls.c.decision, func.count())
                .where(calls.c.tenant == tenant, *conditions)
                .group_by(bucket, calls.c.decision)
            ).all()
        buckets = {}
        if first_day and last_day:
            for day in range((last_day - first_day).days + 1):
                buckets[(first_day + timedelta(days=day)).isoformat()] = {}
        if start:
            step = {"1h": timedelta(minutes=1), "24h": timedelta(hours=1), "7d": timedelta(days=1)}[
                window
            ]
            current = datetime.fromisoformat(start.isoformat()[:width]).replace(tzinfo=UTC)
            while current <= now:
                buckets[current.isoformat()[:width]] = {}
                current += step
        for key, decision, count in rows:
            buckets.setdefault(key, {})[decision] = count
        return {
            "basis": "call_start_utc",
            "interval": {7: "month", 10: "day", 13: "hour", 16: "minute"}[width],
            "window": window,
            "buckets": [
                {"bucket": key, "counts": buckets[key], "total": sum(buckets[key].values())}
                for key in sorted(buckets)
            ],
        }

    def page_calls(
        self, tenant, limit, offset, search="", decision="", agent="", window="all", sort="call_id"
    ):
        stamp, conditions, _, _ = self.call_window(window)
        ordering = {"recent": stamp.desc(), "oldest": stamp.asc(), "call_id": calls.c.call_id}[sort]
        predicate = [calls.c.tenant == tenant, *conditions]
        if search:
            predicate.append(calls.c.call_id.contains(search, autoescape=True))
        if decision:
            predicate.append(calls.c.decision == decision)
        if agent:
            predicate.append(calls.c.agent == agent)
        with self.engine.connect() as conn:
            total = conn.scalar(select(func.count()).select_from(calls).where(*predicate))
            rows = conn.scalars(
                select(calls.c.body)
                .where(*predicate)
                .order_by(ordering, calls.c.call_id)
                .offset(offset)
                .limit(limit)
            )
            return {"total": total, "items": [json.loads(row) for row in rows]}

    def reaudit(self, tenant, call_id, policy):
        with self.engine.connect() as conn:
            original = conn.execute(
                select(calls.c.source, calls.c.trusted).where(
                    calls.c.tenant == tenant, calls.c.call_id == call_id
                )
            ).first()
            if original is None:
                return None
            sample = conn.scalar(
                select(events.c.body)
                .where(events.c.tenant == tenant, events.c.call_id == call_id)
                .limit(1)
            )
        return self.ingest(
            [Event.model_validate_json(sample)],
            policy,
            source=original.source,
            trusted=bool(original.trusted),
            reaudit=True,
        )

    def get_call(self, tenant, call_id):
        with self.engine.connect() as conn:
            row = conn.scalar(
                select(calls.c.body).where(calls.c.tenant == tenant, calls.c.call_id == call_id)
            )
            return json.loads(row) if row else None

    def evidence_offset(self, tenant, call_id, event_id, limit):
        scope = (events.c.tenant == tenant, events.c.call_id == call_id)
        with self.engine.connect() as conn:
            sequence = conn.scalar(
                select(events.c.sequence).where(*scope, events.c.event_id == event_id)
            )
            if sequence is None:
                return None
            preceding = conn.scalar(
                select(func.count()).select_from(events).where(*scope, events.c.sequence < sequence)
            )
        return (preceding // limit) * limit

    def call_events(self, tenant, call_id, limit, offset):
        with self.engine.connect() as conn:
            rows = conn.scalars(
                select(events.c.body)
                .where(events.c.tenant == tenant, events.c.call_id == call_id)
                .order_by(events.c.sequence)
                .offset(offset)
                .limit(limit)
            )
            origin = conn.execute(
                select(calls.c.trusted, calls.c.source).where(
                    calls.c.tenant == tenant, calls.c.call_id == call_id
                )
            ).first()
            provenance = (
                "untrusted_import"
                if not origin or not origin.trusted
                else "authenticated_producer"
                if origin.source.startswith("producer:")
                else "synthetic_fixture"
            )
            return [
                {
                    **(item if provenance == "synthetic_fixture" else self.redact(item)),
                    "provenance": provenance,
                }
                for row in rows
                for item in [json.loads(row)]
            ]

    @staticmethod
    def redact(item):
        item.pop("subject_id", None)
        if "text" in item["payload"]:
            item["payload"] = {"text": "[Transcript withheld]"}
        return item

    def summary(self, tenant, window="all"):
        _, conditions, _, _ = self.call_window(window)
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(calls.c.decision, func.count())
                .where(calls.c.tenant == tenant, *conditions)
                .group_by(calls.c.decision)
            )
            counts = dict(rows.tuples().all())
            total = sum(counts.values())
            p95 = None
            if total:
                p95 = conn.scalar(
                    select(calls.c.elapsed_ms)
                    .where(calls.c.tenant == tenant, *conditions)
                    .order_by(calls.c.elapsed_ms)
                    .offset((95 * total + 99) // 100 - 1)
                    .limit(1)
                )
        return {"counts": counts, "total": total, "p95_ms": p95, "latency_sample": total}

    def put_job(self, record):
        with self.write() as conn:
            insert = self.insert(jobs).values(
                id=record["id"], kind=record["kind"], body=canonical(record)
            )
            conn.execute(
                insert.on_conflict_do_update(
                    index_elements=[jobs.c.id], set_={"body": insert.excluded.body}
                )
            )

    def stream_state(self):
        with self.engine.connect() as conn:
            latest = conn.execute(
                select(ledger.c.id, ledger.c.body).order_by(ledger.c.id.desc()).limit(1)
            ).first()
            entries = conn.execute(
                select(jobs.c.id, jobs.c.kind, jobs.c.body).order_by(jobs.c.id.desc()).limit(24)
            ).all()
        return {
            "system": "ready",
            "ledger_id": latest.id if latest else 0,
            "workloads": [
                {
                    "id": key,
                    "kind": kind,
                    "status": record["status"],
                    "processed": record["processed"],
                    "total": record["total"],
                }
                for key, kind, body in entries
                for record in [json.loads(body)]
            ],
        }

    def get_jobs(self, kind):
        with self.engine.connect() as conn:
            return [
                json.loads(row)
                for row in conn.scalars(
                    select(jobs.c.body)
                    .where(jobs.c.kind == kind)
                    .order_by(jobs.c.id.desc())
                    .limit(100)
                )
            ]

    def get_job(self, job_id, kind):
        with self.engine.connect() as conn:
            row = conn.scalar(select(jobs.c.body).where(jobs.c.id == job_id, jobs.c.kind == kind))
            return json.loads(row) if row else None

    def log(self, tenant, limit, offset):
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(ledger)
                .where(
                    ledger.c.body.contains(
                        canonical("tenant_id") + ":" + canonical(tenant), autoescape=True
                    )
                )
                .order_by(ledger.c.id.desc())
                .offset(offset)
                .limit(limit)
            ).mappings()
            return [
                {
                    **json.loads(row["body"]),
                    "id": row["id"],
                    "hash": row["hash"],
                    "previous": row["previous"],
                }
                for row in rows
            ]

    def verify(self):
        previous = GENESIS
        count = 0
        latest = {}
        review_records = []
        accepted_events = audit_revisions = 0
        with self.engine.connect() as conn:
            if self.sqlite:
                # A SELECT alone does not start a transaction in sqlite3 legacy mode.
                conn.exec_driver_sql("BEGIN")
            else:
                conn = conn.execution_options(isolation_level="REPEATABLE READ")
                conn.begin()
            for row in conn.execute(select(ledger).order_by(ledger.c.id)).mappings():
                try:
                    body = json.loads(row["body"])
                    if row["previous"] != previous or digest([previous, body]) != row["hash"]:
                        return {"valid": False, "broken_at": row["id"]}
                    data = body["data"]
                    if body["action"] == "finding_review":
                        review_records.append(data)
                    if body["action"] == "audit_revision":
                        audit_revisions += 1
                        revision = conn.scalar(
                            select(revisions.c.body).where(revisions.c.id == data["revision_id"])
                        )
                        policy = conn.scalar(
                            select(policies.c.body).where(policies.c.hash == data["policy_hash"])
                        )
                        if (
                            not revision
                            or digest(json.loads(revision)) != data["result_hash"]
                            or not policy
                            or digest(json.loads(policy)) != data["policy_hash"]
                        ):
                            return {"valid": False, "broken_at": row["id"]}
                        latest[data["tenant_id"], data["call_id"]] = data["result_hash"]
                        expected_events = data["events"]
                        if not isinstance(expected_events, dict):
                            return {"valid": False, "broken_at": row["id"]}
                        event_ids = list(expected_events)
                        stored_events = {}
                        for offset in range(0, len(event_ids), 256):
                            selection = select(events).where(
                                events.c.tenant == data["tenant_id"],
                                events.c.event_id.in_(event_ids[offset : offset + 256]),
                            )
                            stored_events.update(
                                (stored.event_id, stored) for stored in conn.execute(selection)
                            )
                        for event_id, checksum in expected_events.items():
                            stored_event = stored_events.get(event_id)
                            if (
                                not stored_event
                                or digest(json.loads(stored_event.body)) != checksum
                            ):
                                return {"valid": False, "broken_at": row["id"]}
                            event = Event.model_validate_json(stored_event.body)
                            if (
                                event.sequence_number != stored_event.sequence
                                or event.call_id != stored_event.call_id
                                or fingerprint(event) != stored_event.fingerprint
                            ):
                                return {"valid": False, "broken_at": row["id"]}
                            accepted_events += 1
                except (ValueError, KeyError, TypeError):
                    return {"valid": False, "broken_at": row["id"]}
                previous = row["hash"]
                count += 1
            for row in conn.execute(select(calls)).mappings():
                try:
                    result = json.loads(row["body"])
                    checksum = latest.pop((row["tenant"], row["call_id"]), None)
                    if (
                        digest(result) != checksum
                        or result["decision"] != row["decision"]
                        or result["agent_id"] != row["agent"]
                        or result["source"] != row["source"]
                        or result["elapsed_ms"] != row["elapsed_ms"]
                        or ("trusted" in result and result["trusted"] != bool(row["trusted"]))
                    ):
                        return {"valid": False, "reason": "Call projection mismatch"}
                except (ValueError, KeyError, TypeError):
                    return {"valid": False, "reason": "Malformed call projection"}
            try:
                persisted_reviews = [
                    (row.finding_id, json.loads(row.body))
                    for row in conn.execute(select(reviews).order_by(reviews.c.id))
                ]
                if persisted_reviews != [(entry["finding_id"], entry) for entry in review_records]:
                    return {"valid": False, "reason": "Review projection mismatch"}
            except (ValueError, TypeError, KeyError):
                return {"valid": False, "reason": "Malformed review projection"}
            valid = (
                not latest
                and previous == conn.scalar(select(head.c.last_hash))
                and accepted_events == conn.scalar(select(func.count()).select_from(events))
                and audit_revisions == conn.scalar(select(func.count()).select_from(revisions))
            )
            return {"valid": valid, "entries": count}
