import cProfile
import json
import pstats
import tracemalloc
from pathlib import Path
from time import perf_counter

from voiceguard.engine import audit
from voiceguard.policy import default_policy
from voiceguard.simulation import Simulation, generate


def main():
    policy = default_policy()
    config = Simulation(calls=1000)
    samples = [generate(config, index)[0] for index in range(config.calls)]

    def replay(semantic):
        for sample in samples:
            audit(sample, policy, trusted=True, semantic=semantic)

    timings = {}
    for semantic in (False, True):
        runs = []
        for _ in range(5):
            started = perf_counter()
            replay(semantic)
            runs.append(perf_counter() - started)
        timings[str(semantic).lower()] = runs
    tracemalloc.start()
    replay(True)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    profiler = cProfile.Profile()
    profiler.runcall(replay, True)
    stats = pstats.Stats(profiler)
    top = sorted(stats.stats.items(), key=lambda entry: entry[1][2], reverse=True)[:10]
    result = {
        "calls": config.calls,
        "semantic_enabled_seconds": timings,
        "peak_python_allocations_bytes": peak,
        "cpu_profile": [
            {"function": f"{Path(key[0]).name}:{key[1]} {key[2]}", "self_seconds": data[2]}
            for key, data in top
        ],
    }
    Path("benchmarks/results/profile.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
