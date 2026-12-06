from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock
from time import perf_counter
from uuid import uuid4

from .benchmark import benchmark
from .engine import Conflict, normalize
from .simulation import generate

TERMINAL = {"COMPLETED", "FAILED", "CANCELLED"}


class JobManager:
    def __init__(self, store, policy):
        self.store = store
        self.policy = policy
        self.lock = Lock()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.active = {}
        for kind in ("simulation", "benchmark"):
            for record in store.get_jobs(kind):
                if record["status"] not in TERMINAL:
                    record.update(status="FAILED", error="Previous process stopped")
                    store.put_job(record)

    def start(self, kind, config):
        with self.lock:
            if len(self.active) >= 2:
                raise Conflict("Both workload slots are occupied")
            job_id = uuid4().hex
            record = {
                "id": job_id,
                "kind": kind,
                "status": "QUEUED",
                "total": config.calls,
                "processed": 0,
                "generated": 0,
                "violations": 0,
                "reviews": 0,
                "failed": 0,
                "config": config.model_dump(mode="json"),
                "elapsed_seconds": 0,
            }
            signal = Event()
            self.active[job_id] = (record, signal)
            try:
                self.store.put_job(record)
                self.executor.submit(self.run, record, signal, config)
            except Exception:
                self.active.pop(job_id)
                raise
            return record.copy()

    def command(self, job_id, action):
        with self.lock:
            active = self.active.get(job_id)
            if not active:
                raise Conflict("Job is no longer active")
            record, signal = active
            transitions = {
                ("RUNNING", "pause"): "PAUSING",
                ("PAUSED", "resume"): "RUNNING",
                ("PAUSED", "cancel"): "CANCELLING",
                ("PAUSING", "cancel"): "CANCELLING",
                ("RUNNING", "cancel"): "CANCELLING",
                ("QUEUED", "cancel"): "CANCELLING",
            }
            next_status = transitions.get((record["status"], action))
            if record["kind"] != "simulation" or not next_status:
                raise Conflict("Invalid job transition")
            record["status"] = next_status
            self.store.put_job(record)
            signal.set()
            return record.copy()

    def run(self, record, signal, config):
        began = perf_counter()
        job_id = record["id"]
        try:
            with self.lock:
                if record["status"] == "CANCELLING":
                    record["status"] = "CANCELLED"
                    return
                record["status"] = "RUNNING"
                self.store.put_job(record)
            if record["kind"] == "benchmark":
                result = benchmark(
                    config.calls,
                    self.policy,
                    concurrency=config.concurrency,
                    store=self.store if config.persistence else None,
                    namespace=job_id[:12],
                    profile=config.profile,
                )
                with self.lock:
                    record.update(result=result, processed=config.calls, generated=config.calls)
            else:
                for index in range(config.calls):
                    while True:
                        with self.lock:
                            if record["status"] == "CANCELLING":
                                record["status"] = "CANCELLED"
                                return
                            if record["status"] == "PAUSING":
                                record["status"] = "PAUSED"
                                self.store.put_job(record)
                            if record["status"] != "PAUSED":
                                break
                            signal.clear()
                        signal.wait()
                    if config.delay_ms:
                        signal.clear()
                        signal.wait(config.delay_ms / 1000)
                    events, scenario, _ = generate(config, index, job_id[:12])
                    try:
                        result = self.process_call(events, scenario, config.streaming)
                        decision = result["decision"]
                    except Conflict:
                        decision = "FAILED"
                    with self.lock:
                        record["generated"] += 1
                        record["processed"] += 1
                        record["violations"] += decision == "VIOLATION"
                        record["reviews"] += decision == "REVIEW_REQUIRED"
                        record["failed"] += decision == "FAILED"
                        record["elapsed_seconds"] = perf_counter() - began
                        if index % 5 == 0:
                            self.store.put_job(record)
            with self.lock:
                record["status"] = "CANCELLED" if record["status"] == "CANCELLING" else "COMPLETED"
        except Exception:
            with self.lock:
                record.update(status="FAILED", error="Workload processing failed")
        finally:
            with self.lock:
                record["elapsed_seconds"] = perf_counter() - began
                try:
                    self.store.put_job(record)
                finally:
                    self.active.pop(job_id, None)

    def process_call(self, events, scenario, streaming):
        if not streaming:
            return self.store.ingest(events, self.policy, source=scenario, trusted=True)
        normalize(events)
        for event in events:
            result = self.store.ingest([event], self.policy, source=scenario, trusted=True)
        return result

    def close(self):
        with self.lock:
            for record, signal in self.active.values():
                if record["kind"] == "simulation" and record["status"] not in TERMINAL:
                    record["status"] = "CANCELLING"
                    signal.set()
        self.executor.shutdown(wait=True)
