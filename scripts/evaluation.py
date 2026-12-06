import argparse
import json
import os
from collections import Counter
from pathlib import Path
from time import perf_counter

import uvicorn

from voiceguard.io import grouped, parse_input
from voiceguard.policy import default_policy
from voiceguard.simulation import Simulation, generate
from voiceguard.store import Store


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--check", action="store_true", help="Run sample evaluation and exit")
    args = parser.parse_args()
    began = perf_counter()
    store = Store(os.getenv("VOICEGUARD_DB", "sqlite:///voiceguard.db"))
    policy = default_policy()
    sample = parse_input(Path("data/samples/calls.jsonl").read_bytes())
    expected_imports = json.loads(Path("data/samples/expected-decisions.json").read_text())
    outcomes = Counter()
    mismatches = []
    seen = set()

    def record(counts, call_id, actual, expected):
        counts[actual] += 1
        if actual != expected:
            mismatches.append({"call_id": call_id, "expected": expected, "actual": actual})

    for group in grouped(sample):
        call_id = group[0].call_id
        seen.add(call_id)
        actual = store.ingest(group, policy)["decision"]
        record(outcomes, call_id, actual, expected_imports.get(call_id))
    for call_id in sorted(expected_imports.keys() - seen):
        mismatches.append(
            {"call_id": call_id, "expected": expected_imports[call_id], "actual": None}
        )

    generated = Counter()
    config = Simulation(calls=24, seed=775, tenants=1)
    for index in range(config.calls):
        batch, scenario, expected = generate(config, index, "evaluation")
        actual = store.ingest(batch, policy, source=scenario, trusted=True)["decision"]
        record(generated, batch[0].call_id, actual, expected)
    integrity = store.verify()
    store.engine.dispose()
    print(
        json.dumps(
            {
                "imported": outcomes,
                "synthetic": generated,
                "integrity": integrity,
                "decision_mismatches": mismatches,
                "elapsed_seconds": perf_counter() - began,
            }
        ),
        flush=True,
    )
    if not integrity["valid"] or mismatches:
        return 1
    if not args.check:
        uvicorn.run("voiceguard.main:app", host=args.host, port=args.port, limit_concurrency=64)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
