# Phase 2 local measurement methodology

Windows 11, Intel Core i7-1360P, 16 logical processors and Python 3.12.16. Local Uvicorn and SQLite WAL used one server process. Test processes and browser/packaging work shared the host, so wall-clock differences from Phase 1 are observational. Core and persistence throughput include generation; recorded per-call samples start after generation. HTTP fixtures were generated before timing, and request latency includes transport, validation, replay, transaction and response serialization. HTTP fixtures are synthetic imports, so privileged claims remain untrusted.

| Workload | Calls | Calls/s | P95 |
| --- | ---: | ---: | ---: |
| Core replay | 100,000 | 2,112.08 | 0.345 ms |
| SQLite persistence | 10,000 | 116.70 | 14.913 ms |
| HTTP, concurrency 1 | 400 | 53.04 | 30.22 ms |
| HTTP, concurrency 4 | 400 | 61.59 | 106.05 ms |
| HTTP, concurrency 8 | 400 | 85.47 | 123.94 ms |
| HTTP, concurrency 16 | 400 | 96.09 | 244.08 ms |
| HTTP, concurrency 8, ten calls/request | 400 | 97.73 | 2,422.41 ms/request |
| HTTP sustained, concurrency 8 | 2,000 | 77.60 | 120.81 ms |

Each HTTP run preserved the accepted count and returned revision 1 after a repeated submission. There were no HTTP errors or timeouts. The sustained run took 25.77 seconds and verified 2,000 accepted call rows twice, over REST and through an independent read-only SQLite connection. It processed 621.31 events/s with P99 1,684.92 ms and read P95 71.24 ms over 317 simultaneous read samples. High latency at higher concurrency is consistent with the design's one SQLite writer. The instrumentation does not attribute individual tails to any one component. The 100,000/day average is 1.157 calls/s; production peak load, RSS, queue saturation, PostgreSQL and 100,000 persisted calls were not measured.

The deterministic fixture-positive class is any confirmed invariant violation. Negative is a fully evaluated call with no deterministic violation. Three incomplete cases are counted as abstentions. Held-out seeds 31,917, 120,033 and 970,147 exercised 21 non-conflicting scenario families with heuristic matching disabled. Separate manually specified test cases falsify temporal and storage behavior. The semantic positive class is text independently labeled deserving a review signal, including attempted injection. It is not an agent policy violation. The 20 authored utterances include paraphrases, negation, quotations, Unicode and actor variants. Two ambiguous cases stay outside binary scoring.

| Evaluation | TP | TN | FP | FN | Precision | Recall | F1 | Specificity | Review | Incomplete |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Deterministic | 36 | 24 | 0 | 0 | 100% | 100% | 100% | 100% | 0% | 4.76% |
| Semantic | 6 | 8 | 1 | 3 | 85.71% | 66.67% | 75.00% | 88.89% | 40% | 0% |

Semantic misses include a paraphrased instruction override, an implied collection threat, and an unsupported underwriting guarantee stated without known trigger phrases. The false positive used a statement about guaranteed approval in a negated context outside the matcher's immediate negation window. Labeled fixtures are small and do not estimate real-customer accuracy. No semantic score is a calibrated probability.

Re-run accuracy with `uv run --locked python -m voiceguard.accuracy`. Run the HTTP harness against a fresh evaluation instance on port 8127 with `uv run --locked python scripts/http_benchmark.py --calls 2000 --database PATH --sustained`. Retain the raw files under `benchmarks/results/`.

