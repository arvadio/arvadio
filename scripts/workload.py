"""Local coordination benchmark with a deterministic simulated provider."""

import argparse
import json
import os
import platform
import resource
import tempfile
import time
from pathlib import Path
from threading import Event, Lock

from langchain_core.runnables import RunnableLambda

from arvadio import __version__
from arvadio.engine import Manager, SubmissionError
from arvadio.store import CapacityError


def exercise(count, capacity):
    with tempfile.TemporaryDirectory() as directory:
        gate = Event()
        lock = Lock()
        arrivals = []

        def simulate(prompt):
            with lock:
                arrivals.append(prompt)
            if not gate.wait(120):
                raise TimeoutError
            time.sleep(0.1)
            return prompt

        managers = [
            Manager(
                RunnableLambda(simulate),
                Path(directory) / "index.sqlite",
                max_workers=capacity,
            )
            for _ in range(2)
        ]
        tids = [managers[i % 2].store.create(str(i)) for i in range(count)]
        records = []
        rejected = 0
        begin = time.perf_counter()
        for i in range(count):
            m = managers[i % 2]
            owner = str(i)
            tid = tids[i]
            start = time.time()
            try:
                worker = m.submit(owner, tid, "", prompt=owner.zfill(32))
            except (CapacityError, SubmissionError):
                rejected += 1
                continue
            records.append((worker, m, owner, tid, start))
        gate.set()
        latencies = []
        for worker, m, owner, tid, start in records:
            worker.join(30)
            row = m.store.get(owner, tid)
            if row["status"] != "completed" or row["history"][-1][1] != owner.zfill(32):
                raise RuntimeError("Missing or misrouted terminal result")
            latencies.append((row["updated"] - start) * 1000)
        duration = time.perf_counter() - begin
        latencies.sort()
        print(
            json.dumps(
                {
                    "version": __version__,
                    "python": platform.python_version(),
                    "platform": platform.platform(),
                    "logical_cpus": os.cpu_count(),
                    "simulated_delay_ms": 100,
                    "payload_bytes": 32,
                    "offered": count,
                    "accepted": len(records),
                    "rejected": rejected,
                    "workers": capacity,
                    "elapsed_s": round(duration, 3),
                    "completed_per_second": round(len(records) / duration, 1),
                    "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    **{
                        f"p{p}_ms": round(latencies[(len(records) - 1) * p // 100], 1)
                        for p in (50, 95, 99)
                    },
                }
            )
        )
        for m in managers:
            m.store.db.close()
        if len(records) != min(count, capacity) or len(arrivals) != len(records):
            raise RuntimeError("Unexpected admission result")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--capacity", type=int, default=100)
    args = parser.parse_args()
    exercise(args.count, args.capacity)
