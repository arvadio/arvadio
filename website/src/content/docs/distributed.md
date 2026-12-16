---
title: Worker coordination and limits
description: Understand single-host execution, shared SQLite metadata, cancellation, recovery and the limits of independent replicas.
---
**0.9 Alpha.** One application worker is the recommended starting point. Independent hosts and network filesystems are unsupported. A remote LangGraph saver alone cannot coordinate workers.

## Observe disconnect and stop

```python title="app.py"
from time import sleep
import arvadio

def report(topic):
    for part in ["Reading ", topic, "… ", "Report ready."]:
        sleep(0.5)
        yield part

arvadio.serve(report, share=False, storage="reports.sqlite")
```

Run `arvadio run app.py --no-share`. Submit a topic and refresh. Disconnecting leaves the worker active. Try Stop on the next run. A blocking call may finish after the request to stop. Completed tool effects remain.

## Same-host coordination

SQLite records admission, request digest, execution ID, timestamps, graph version and status. A per-thread OS lock prevents overlapping workflow writes on local disk. Two instances sharing the same index and saver can observe a run. A stop request marks the ledger. The owner polls it cooperatively. A process exit releases the lock. On startup or read, Arvadio reconciles the last saved checkpoint or marks the attempt interrupted. Check side effects before restarting a step. A heartbeat does not revoke a live process holding the lock.

The service admits work directly up to its limits. There is no durable queue. Use a gateway to bound incoming requests, implement tenant fairness and control request rates outside the run endpoint. See [replay and execution states](/protocol/).

## Multi-host design boundary

Before serving through independent replicas, provide a shared durable coordinator, transactional state changes, renewable leases with fencing, isolated workers, retained events, owner routing and deliberate recovery policies. Use private object storage and scoped credentials. Publish crash, cancellation, rolling upgrade, cost and sustained workload results before claiming support. Kubernetes replica counts alone cannot provide those guarantees.
