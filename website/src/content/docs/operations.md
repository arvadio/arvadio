---
title: Operate and recover a deployment
description: Run health checks, recover interrupted work, validate backups and interpret Arvadio workload measurements.
---
## Establish a baseline

This private test service lets you confirm that a writable metadata file survives a restart. Use Python 3.12 with the [0.10.0 package](/versions/).

```python title="app.py"
import arvadio

def check(question):
    return "Application path reached."

arvadio.serve(check, storage="pilot.sqlite", share=False)
```

Run `arvadio run app.py --no-share`. Check `curl -f http://127.0.0.1:8501/health` and `curl -f http://127.0.0.1:8501/ready`. Send a message and restart. Liveness checks the process. Readiness reads metadata and runs the optional operator probe. Test model availability, write access, storage capacity and identity separately.

## Triage by symptom

| Symptom | Operator action |
| --- | --- |
| No incremental output | Inspect SSE response timing, disable proxy buffering and check timeouts. Reconnect with the last applied event ID. |
| 429 or rising cost | Stop new admissions, inspect provider quotas and usage by tenant, cap model output and tool calls. Retry only repeatable operations with bounded exponential backoff and jitter. |
| Database unavailable | Withdraw readiness at the gateway, check permissions and free space, verify backups and restore before resuming writes. |
| Stuck or interrupted run | Ask for cancellation. After the deadline, isolate the worker, inspect external effects and reconcile the latest checkpoint before replay. |
| Stale approval | Verify reviewer role, execution ID, graph version and decision age. Obtain a fresh proposal. Do not override expiry by editing metadata. |
| Suspected unauthorized access | Suspend affected routes and sessions, preserve minimal evidence, rotate credentials and involve the incident owner. Follow [private reporting](https://github.com/arvadio/arvadio/blob/main/SECURITY.md). |

## Back up and recover

Drain traffic and stop writes. Back up metadata, saver, tool ledger, documents and authorization configuration at one consistent boundary. Use SQLite's backup API or `sqlite3 pilot.sqlite ".backup 'snapshot.sqlite'"`. Copying a live database file alone can miss WAL records. Encrypt backups and restrict restore privileges.

Restore to a separate directory. Run `PRAGMA integrity_check`, compare row counts, test two identities and resume one harmless approval. Verify deleted items remain deleted. Measure the age of the snapshot and recovery duration against the client's agreed objectives. Rehearse before schema changes. On rollback restore matching application, checkpoint and database versions together.

## Observe service quality

The synchronous `Production.observe` callback receives owner hash, thread, execution, elapsed seconds, terminal status and reported usage. Export aggregates through your telemetry service. Track active workers, rejection rate, time to first event, completion latency, interrupted jobs, database errors and spend separately. Keep user IDs and prompts out of metric labels. The service owner should page on persistent readiness failure and investigate rising errors before adding capacity.

## Reproduce the local benchmark

Run `python scripts/workload.py` and `python scripts/workload.py --count 1000` in the checkout. [Raw measurements](https://github.com/arvadio/arvadio/blob/main/docs/evidence/local-0.9.jsonl) used Linux x86-64, five logical CPUs, Python 3.12.14, local SQLite WAL, two managers in one process and 32-byte inputs. The simulated provider waited on a common start gate and then slept 100 ms. Threads were created before timing. Latency includes waiting for the admission loop. No HTTP clients, external models or billable calls were involved.

| Offered | Completed | Rejected | p50 / p95 / p99 ms | Peak RSS KiB |
| --- | --- | --- | --- | --- |
| 100 | 100 | 0 | 1053 / 1435 / 1482 | 77488 |
| 1000 | 100 | 900 | 962 / 1082 / 1107 | 77836 |

Each admitted run returned its own expected result. The capacity was explicitly raised to 100. This is a short admission experiment. It does not measure 1,000 active runs, independent replicas, sustained availability or provider cost. A first stress attempt with rollback journaling and timed thread creation exceeded the harness deadline. Remeasure on the target storage and workload.

## Send run metrics and traces to OpenTelemetry

Install the telemetry extra and the SDK in the service environment. Use `pip install 'arvadio[telemetry]' opentelemetry-sdk` or `uv add 'arvadio[telemetry]' opentelemetry-sdk` with version 0.10.0. For a source build, replace the first dependency with `'.[telemetry]'`.

With the host's tracer and meter providers configured, attach the observer to the [production policy](/production/) before creating the app.

```python
from dataclasses import replace
from arvadio.telemetry import observer

policy = replace(policy, observe=observer())
```

Configure exporters at process startup and flush them during shutdown. Without providers the OpenTelemetry API uses no-op instruments. Enable INFO on `arvadio.runs` for JSON outcome logs. This hook replaces an existing observer, so compose callbacks if you also need an audit trail.

Chart `arvadio.run.duration` in seconds and `arvadio.run.outcomes` by `arvadio.status`. Inspect failed and timed-out outcomes separately. Compare `arvadio.run.reported` with `arvadio.run.models` before relying on token totals. Missing provider reports can cause undercounting. Reconcile with provider invoices for billing. Each span represents an execution segment, including a pause or resume. The observer excludes prompts, identities, run IDs and thread IDs.

## Inspect a run

On your own machine, launch `arvadio run app.py --debug --no-share`. Open **Developer trace** under a reply to see observed event IDs, parent relationships, start and end timestamps, status and available token counters. For the authenticated API, require a specific developer role for both `GET /api/trace` and `trace:read`. Fetch `/api/trace?id=…` for a conversation you own. The trace excludes raw prompts, tool arguments and model reasoning. Token totals depend on provider reports.

To expose counters to Prometheus, install `opentelemetry-sdk` and `opentelemetry-exporter-prometheus` with your service. Before creating the observer in your worker, configure the SDK once.

```python
from opentelemetry import metrics
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.sdk.metrics import MeterProvider
from prometheus_client import start_http_server

reader = PrometheusMetricReader()
metrics.set_meter_provider(MeterProvider(metric_readers=[reader]))
start_http_server(9464, addr="127.0.0.1")
```

Submit a test request, scrape `http://127.0.0.1:9464/metrics` locally and look for `arvadio_run`. Restrict collector access. Configure a single worker per metrics port.

## Kubernetes deployment template

The [one-pod manifest](https://github.com/arvadio/arvadio/blob/main/deploy/single-host.yaml) runs the mounted support example. Replace the image with your reviewed build. Supply the `support-oidc` Secret and configure a TLS gateway with the [production settings](/production/). Use a CSI volume supporting `ReadWriteOncePod` and local SQLite locking semantics. Verify permissions, probes and backups in staging. This template has not been validated on a live cluster. Keep one replica. Redis and PostgreSQL coordination across independent hosts are outside this deployment.


## PostgreSQL load and recovery exercise

The [distributed setup](/distributed/) was exercised on one Linux machine with PostgreSQL 16, two Uvicorn APIs, two workers and a local Nginx TLS proxy. A 32-user Locust run used a synthetic two-chunk reply and 6–10 seconds between conversations. The first trial used a four-second lease. Five history checks failed in 4,805 requests while workers logged expired claims. After increasing the fixture lease to 30 seconds, a fresh two-hour run completed 26,058 conversations with 130,290 HTTP requests and zero recorded failures.

| Measurement | Median | p95 | p99 |
| --- | ---: | ---: | ---: |
| All requests | 45 ms | 590 ms | 1.6 s |
| Run admission | 64 ms | 330 ms | 740 ms |
| Complete SSE response | 380 ms | 1.5 s | 3.7 s |

The slowest request took 27.1 seconds. Peak resident memory across 474 samples stayed under 94 MiB per Arvadio process. The load generator shared the test host with other jobs. Two separate synchronous replication drills recovered a queued job in 1.17 and 1.34 seconds after killing the primary and promoting a standby. The first reconnect returned 503. Retrying the identical request recovered the original execution. These results apply to the fixture and local network only. Measure your own model, provider latency, memory, database recovery and multi-host workload before setting targets.

## Three examples to try

1. Record idle memory before the first request to establish a baseline.
2. Run the same workload twice and compare p95 with the median. A slow tail may be hidden by the average.
3. Stop sending requests. Inspect memory and queue depth after workers drain before increasing concurrency.
