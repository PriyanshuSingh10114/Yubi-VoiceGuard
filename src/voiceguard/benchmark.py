from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from platform import platform, python_version
from statistics import median
from time import perf_counter

from .engine import audit
from .simulation import Simulation, generate


def benchmark(count, policy, *, concurrency=1, store=None, namespace="bench", profile="mixed"):
    warm = Simulation(calls=100, seed=9182)
    for index in range(20):
        audit(generate(warm, index)[0], policy, trusted=True)
    config = Simulation(calls=count, seed=42, scenario=profile)
    durations = []
    matrix = Counter()
    families = Counter()

    def process(sample):
        events, family, expected = sample
        start = perf_counter()
        if store is None:
            result = audit(events, policy, trusted=True)
        else:
            result = store.ingest(events, policy, source="benchmark", trusted=True)
        return (perf_counter() - start) * 1000, family, expected, result["decision"]

    began = perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        for start in range(0, count, 128):
            chunk = (
                generate(config, index, namespace)
                for index in range(start, min(start + 128, count))
            )
            for elapsed, family, expected, actual in executor.map(process, chunk):
                durations.append(elapsed)
                matrix[(expected, actual)] += 1
                families[(family, expected == actual)] += 1
    elapsed = perf_counter() - began
    durations.sort()
    return {
        "calls": count,
        "concurrency": concurrency,
        "mode": "persistence" if store else "core",
        "profile": profile,
        "seconds": elapsed,
        "calls_per_second": count / elapsed,
        "p50_ms": median(durations),
        "p95_ms": durations[(95 * count + 99) // 100 - 1],
        "p99_ms": durations[(99 * count + 99) // 100 - 1],
        "matrix": {f"{expected}/{actual}": total for (expected, actual), total in matrix.items()},
        "scenarios": {f"{name}/{matched}": total for (name, matched), total in families.items()},
        "timestamp": datetime.now(UTC).isoformat(),
        "python": python_version(),
        "platform": platform(),
        "policy_hash": policy.hash,
    }
