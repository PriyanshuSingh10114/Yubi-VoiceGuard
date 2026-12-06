"""Replay defensive synthetic audit traffic against a local VoiceGuard instance."""

import argparse
import asyncio
import json
import os
import platform
import sqlite3
import time
from pathlib import Path
from uuid import uuid4

import httpx

from voiceguard.simulation import Simulation, generate


async def exercise(base, size, concurrency, batch_size, database=None):
    namespace = "http-" + uuid4().hex[:10]
    config = Simulation(calls=size, tenants=1, scenario="authenticated_disclosure")
    calls = [
        [event.model_dump(mode="json") for event in generate(config, idx, namespace)[0]]
        for idx in range(size)
    ]
    batches = [calls[start : start + batch_size] for start in range(0, size, batch_size)]
    latencies, reads, errors = [], [], []
    success = accepted = events = 0
    async with httpx.AsyncClient(base_url=base, timeout=15, trust_env=False) as client:
        started = time.perf_counter()

        async def worker(items):
            nonlocal success, accepted, events
            for batch in items:
                began = time.perf_counter()
                try:
                    response = await client.post(
                        "/api/v1/events/batch", json=[event for call in batch for event in call]
                    )
                    response.raise_for_status()
                    returned = response.json()["items"]
                    if len(returned) != len(batch):
                        raise ValueError("audit count mismatch")
                except (httpx.HTTPError, ValueError) as error:
                    errors.append(type(error).__name__)
                    continue
                latencies.append(1000 * (time.perf_counter() - began))
                success += 1
                accepted += len(returned)
                events += sum(item["event_count"] for item in returned)

        async def read_during_ingest():
            while accepted < size and not finished.is_set():
                begin = time.perf_counter()
                try:
                    response = await client.get("/api/v1/calls", params={"limit": 1})
                    response.raise_for_status()
                    reads.append(1000 * (time.perf_counter() - begin))
                except httpx.HTTPError as error:
                    errors.append("read:" + type(error).__name__)
                await asyncio.sleep(0.05)

        finished = asyncio.Event()
        reader = asyncio.create_task(read_during_ingest())
        await asyncio.gather(*(worker(batches[i::concurrency]) for i in range(concurrency)))
        wall = time.perf_counter() - started
        finished.set()
        await reader
        query = {"search": namespace, "limit": 1}
        persisted = (await client.get("/api/v1/calls", params=query)).json()["total"]
        duplicate = await client.post("/api/v1/events/batch", json=calls[0])
        duplicate.raise_for_status()
        duplicate_revision = duplicate.json()["items"][0]["revision"]
        assert persisted == accepted and duplicate_revision == 1

    disk_count = None
    if database:
        uri = Path(database).resolve().as_uri() + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as db:
            disk_count = db.execute(
                "SELECT count(*) FROM calls WHERE tenant = ? AND call_id LIKE ?",
                ("tenant-1", namespace + "-%"),
            ).fetchone()[0]
        assert disk_count == persisted

    def percentile(samples, fraction):
        if not samples:
            return None
        return sorted(samples)[(len(samples) * fraction + 99) // 100 - 1]

    return {
        "calls_requested": size,
        "batch": batch_size,
        "concurrency": concurrency,
        "seconds": wall,
        "requests_per_second": success / wall,
        "calls_per_second": accepted / wall,
        "events_per_second": events / wall,
        "persisted": persisted,
        "sqlite_count": disk_count,
        "duplicate_revision": duplicate_revision,
        "errors": errors,
        "error_rate": (len(batches) - success) / len(batches),
        "timeouts": sum("Timeout" in e for e in errors),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "p99_ms": percentile(latencies, 99),
        "read_samples": len(reads),
        "read_p95_ms": percentile(reads, 95),
    }


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=8127, type=int)
    parser.add_argument("--calls", default=400, type=int)
    parser.add_argument("--database")
    parser.add_argument("--sustained", action="store_true")
    args = parser.parse_args()
    results = []
    configurations = [(8, 1)] if args.sustained else [(1, 1), (4, 1), (8, 1), (16, 1), (8, 10)]
    for concurrency, batch in configurations:
        results.append(
            await exercise(
                f"http://127.0.0.1:{args.port}", args.calls, concurrency, batch, args.database
            )
        )
    report = {
        "platform": platform.platform(),
        "cpu": os.environ.get("PROCESSOR_IDENTIFIER"),
        "logical_processors": os.cpu_count(),
        "python": platform.python_version(),
        "runs": results,
    }
    name = "http-phase2-sustained.json" if args.sustained else "http-phase2.json"
    Path("benchmarks/results", name).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    asyncio.run(main())
