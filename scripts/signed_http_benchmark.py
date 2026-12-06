"""Measure signed ingestion in a disposable local VoiceGuard deployment."""

import argparse
import asyncio
import json
import os
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

from voiceguard.producer import sign

PATH = "/api/v1/producer/events"
TENANTS = ("bench-a", "bench-b")


def fixture(index):
    tenant = TENANTS[index % len(TENANTS)]
    variant = (index // len(TENANTS)) % 5
    decision = ("PASS", "VIOLATION", "INCOMPLETE", "PASS", "PASS")[variant]
    steps = [
        ("CALL_STARTED", "system", {}),
        ("AUTHENTICATION_SUCCEEDED", "system", {}),
        ("CONSENT_GRANTED", "system", {}),
        ("SENSITIVE_DATA_DISCLOSED", "agent", {"target_tenant": tenant, "category": "balance"}),
        ("CALL_ENDED", "system", {}),
    ]
    body = [
        {
            "tenant_id": tenant,
            "call_id": f"hardening-{index}",
            "event_id": f"hardening-{index}-{sequence}",
            "agent_id": f"agent-{index % 13}",
            "event_type": kind,
            "actor": actor,
            "payload": payload,
            "sequence_number": sequence,
            "event_timestamp": f"2025-04-01T10:00:0{sequence}Z",
            "received_timestamp": f"2025-04-01T10:00:0{sequence}Z",
        }
        for sequence, (kind, actor, payload) in enumerate(steps, 1)
        if not (sequence == 2 and variant == 2)
    ]
    if variant == 1:
        body[1]["event_type"] = "AUTHENTICATION_FAILED"
    if variant == 3:
        body.reverse()
    return tenant, decision, body


async def exercise(url, total, concurrency):
    producers = json.loads(os.environ["VOICEGUARD_PRODUCERS"])
    operator = os.environ["VOICEGUARD_OPERATOR_KEY"]
    statuses, errors, expected = Counter(), Counter(), {tenant: Counter() for tenant in TENANTS}
    timings, read_timings = [], []
    requests, accepted, event_count = 0, 0, 0
    finished = asyncio.Event()
    started = time.perf_counter()

    async with httpx.AsyncClient(base_url=url, timeout=15, trust_env=False) as client:

        async def send(tenant, events):
            nonlocal requests
            content = json.dumps(events, separators=(",", ":")).encode()
            stamp, nonce = str(int(time.time())), uuid4().hex
            secret = bytes.fromhex(producers[tenant]["secret_hex"])
            headers = {
                "x-producer-key-id": tenant,
                "x-producer-timestamp": stamp,
                "x-producer-nonce": nonce,
                "x-producer-signature": sign(secret, tenant, stamp, nonce, "POST", PATH, content),
            }
            requests += 1
            before = time.perf_counter()
            try:
                response = await client.post(PATH, content=content, headers=headers)
            except httpx.RequestError as error:
                errors[type(error).__name__] += 1
                return None
            timings.append((time.perf_counter() - before) * 1000)
            statuses[response.status_code] += 1
            return response

        async def worker(worker_id):
            nonlocal accepted, event_count
            for index in range(worker_id, total, concurrency):
                tenant, decision, events = fixture(index)
                response = await send(tenant, events)
                if response is None or response.status_code != 200:
                    errors["primary_rejected"] += 1
                    continue
                row = response.json()["items"][0]
                accepted += 1
                event_count += len(events)
                expected[tenant][decision] += 1
                if row["decision"] != decision or row["revision"] != 1:
                    errors["decision_or_revision"] += 1
                if index % 100 == 0:
                    duplicate = await send(tenant, events)
                    if duplicate is None or duplicate.status_code != 200:
                        errors["duplicate_rejected"] += 1
                    elif duplicate.json()["items"][0]["revision"] != 1:
                        errors["duplicate_revision"] += 1
                    conflicting = [{**events[0], "actor": "operator"}, *events[1:]]
                    result = await send(tenant, conflicting)
                    if result is None or result.status_code != 409:
                        errors["conflict_not_rejected"] += 1
                if accepted % 5000 == 0:
                    print(f"Accepted {accepted}/{total}", flush=True)

        async def reader():
            while not finished.is_set():
                before = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/calls?limit=1",
                        headers={"x-operator-key": operator, "x-tenant-id": TENANTS[0]},
                    )
                    response.raise_for_status()
                    read_timings.append((time.perf_counter() - before) * 1000)
                except httpx.HTTPError as error:
                    errors["read_" + type(error).__name__] += 1
                await asyncio.sleep(0.25)

        observer = asyncio.create_task(reader())
        try:
            await asyncio.gather(*(worker(worker_id) for worker_id in range(concurrency)))
        finally:
            finished.set()
            await observer
        seconds = time.perf_counter() - started
        persisted = {}
        for tenant in TENANTS:
            response = await client.get(
                "/api/v1/dashboard/summary",
                headers={"x-operator-key": operator, "x-tenant-id": tenant},
            )
            response.raise_for_status()
            persisted[tenant] = response.json()
            if persisted[tenant]["counts"] != expected[tenant]:
                errors["stored_decisions"] += 1

    def percentile(samples, p):
        return sorted(samples)[(len(samples) * p + 99) // 100 - 1] if samples else None

    return {
        "requested": total,
        "http_requests": requests,
        "accepted": accepted,
        "unique_persisted": sum(row["total"] for row in persisted.values()),
        "events": event_count,
        "concurrency": concurrency,
        "seconds": seconds,
        "calls_per_second": accepted / seconds,
        "status_counts": dict(statuses),
        "errors": dict(errors),
        "expected": {tenant: dict(counts) for tenant, counts in expected.items()},
        "persisted": persisted,
        "request_latency_ms": {f"p{p}": percentile(timings, p) for p in (50, 95, 99)},
        "read_p95_ms": percentile(read_timings, 95),
        "read_samples": len(read_timings),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--calls", type=int, default=100000)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    url = urlsplit(args.url)
    if url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port:
        parser.error("use an isolated container published on an explicit loopback port")
    if url.port == 8000 or not 1 <= args.calls <= 100000 or not 1 <= args.concurrency <= 16:
        parser.error("use a disposable port and a bounded workload")
    report = asyncio.run(exercise(args.url, args.calls, args.concurrency))
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(report["accepted"] != args.calls or bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
