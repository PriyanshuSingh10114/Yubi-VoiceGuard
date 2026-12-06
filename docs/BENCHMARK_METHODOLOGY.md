# Benchmark methodology

Seed 42 drives mixed synthetic calls, with independent scenario labels. Each run warms 20 core audits using another seed. The wall clock uses Python's monotonic performance counter and includes generation, bounded dispatch and result aggregation. A per-call sample starts inside the worker after generation. Core includes state replay and heuristic matching. Persistence includes the SQLite transaction and commit. Dashboard latency is an ingestion timing and has a different measurement boundary from the harness.

P95 and P99 are nearest-rank percentiles. Wall time and observed decision matrices are saved under `benchmarks/results/`. Threads operate on windows of at most 128 generated calls. The pool size in the result is the requested concurrency. Benchmarks use fresh call identities.

The 100,000 fixture results were 34,886 violations, 28,883 review-required, 7,257 incomplete, and 28,974 pass. The observed and independently assigned call-level labels matched in this workload. Metrics are limited to the generator's covered patterns. A real validation set, finding-level labels, and varied policies are needed to estimate generalization.

`scripts/profile_core.py` runs five repetitions each with and without heuristic matching on 1,000 pregenerated calls and writes cProfile self-times. On the recorded run, the replay passes ranged from 58.5 to 66.9 ms without matching and 79.5 to 99.2 ms with matching. Tracemalloc reported 12,667 B peak incremental Python allocations after fixture generation. That excludes resident memory, fixtures, and native memory. In the profile the replay loop and regex searches were the largest self-time entries. The harness does not measure RSS or full HTTP ingestion throughput.

The thread-pool comparison shows lower throughput for four workers on the 10,000-call core workload and higher persistence P95 with four workers. SQLite serializes writes and the GIL limits parallel Python replay. This is an observed comparison, not an optimization claim. A second 10,000-call core run delivered 1,815.4 calls/s versus 2,257.9 on the first. Host load was uncontrolled. Use repeated measurements and storage profiling before choosing a production worker count.

