---
title: PostgreSQL workers and failover
description: Run stateless API replicas and PostgreSQL workers, choose a retry policy and test recovery under load.
---
Use SQLite for a single host. For multiple application hosts, Arvadio 0.11.1 supports PostgreSQL coordination. A LangGraph saver stores graph state separately. The examples below distinguish the two deployment modes.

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

With SQLite the service admits work directly up to its limits. There is no durable queue. Use a gateway to bound incoming requests, implement tenant fairness and control request rates outside the run endpoint. See [replay and execution states](/protocol/).

## Split the API from execution

Install the PostgreSQL and identity extras for 0.11.1.

```bash
pip install 'arvadio[postgres,oidc]==0.11.1'
```

For an existing application, wire the same workflow and identity directory into both roles. The API verifies incoming credentials. A worker looks up membership again from the tenant and subject, without storing a bearer token. Return `None` for a revoked user. The [runbook example](https://github.com/arvadio/arvadio/blob/main/examples/cluster/service.py) implements these functions.

```python
import os
import arvadio
from my_app import workflow, authenticate, authorize, lookup_principal

app = arvadio.serve(
    workflow,
    asgi=True,
    storage=os.environ["DATABASE_URL"],
    production=arvadio.Production(
        authenticate, authorize, "support-v1",
        resolve=lookup_principal,
        worker_mode=os.environ["ARVADIO_ROLE"],
        lease_seconds=30,
        max_attempts=1,
    ),
)
```

Start separate processes using `ARVADIO_ROLE=api uvicorn app:app` and `ARVADIO_ROLE=worker uvicorn app:app --port 8502`. Run the ASGI lifespan. Keep workflow versions and quotas identical. Only route browser traffic to API processes. An API can serve another replica’s chat history or stream. Workers expose only health and readiness routes.

### Storage and failure semantics

- Supply a PostgreSQL URI such as `postgresql://app@writer.example.org/arvadio?sslmode=verify-full&target_session_attrs=read-write` through your secret manager. Use a dedicated database and application role with permission to create and maintain the arvadio schema. Use a direct writer connection. Keep the same database across restarts. A SQLite metadata file is never migrated implicitly.
- For LangGraph, compile with a shared durable saver such as PostgresSaver. Run saver setup once and keep its connections open for the application lifetime. Never use a local file saver across hosts. Queue transactions cannot roll back graph writes or external actions.
- Submit a unique `Idempotency-Key` for each POST to `/api/run`. Retry a lost response with the same chat, body and key. A conflicting body returns 409. The deduplication record lasts until chat deletion. Creating a chat and other mutations do not have this guarantee.
- Admission writes the run and job together. Workers claim available jobs with row locks and skip locked jobs. A renewable lease protects progress and final writes. Older workers lose permission to commit after reassignment. Stop is cooperative. A stalled process can still finish an external call.
- The default records an expired attempt as interrupted. Check downstream records before continuing. Only enable additional attempts for repeatable callables. Graphs require one attempt. Set the lease above observed process pauses, directory latency and database stalls. Longer leases delay recovery.
- Limits count queued and executing work. The queue holds prompts and approval data until resolution. Protect backups and apply your own retention policy to histories, graph checkpoints and business data. Uploads and regeneration are disabled in this profile.

### Deploy in staging

1. Provision a replicated writer with backups. The optional [RDS template](https://github.com/arvadio/arvadio/blob/main/deploy/postgres-rds.yaml) creates billable private Multi-AZ PostgreSQL infrastructure with deletion protection. Review regional support and cost before deployment. Create an application role separately. Keep admin credentials outside pods.
2. Build from the repository root using `docker build -f deploy/cluster.Dockerfile -t registry.example.com/arvadio-runbook:v1 .`. Publish to your private registry and replace both image placeholders in the [Kubernetes manifest](https://github.com/arvadio/arvadio/blob/main/deploy/cluster.yaml) with the reviewed image digest.
3. Provide Secret `arvadio-runtime` with DATABASE_URL, ISSUER, AUDIENCE, JWKS_URL and FORWARDED_ALLOW_IPS restricted to the trusted gateway. Mount Secret `arvadio-directory` with the database CA chain as `ca.pem` and a directory snapshot like `{"acme":["subject-123"]}` as `members.json`. Volume updates propagate asynchronously. Use an authoritative directory callback when immediate revocation is required.
4. Apply the manifest to a staging namespace with at least two schedulable hosts. Terminate HTTPS at your gateway, forward verified bearer credentials, preserve Host and the HTTPS scheme, disable SSE buffering and route to Service arvadio on 8501. Restrict direct pod access. Kubernetes maintains two replicas of each role and restarts unhealthy containers. The internal Service balances API connections.
5. Monitor queue age, worker heartbeats, database connections, replication lag, 503s, latency and memory. Readiness requires a reachable store and a recent matching worker heartbeat. Liveness checks the process. Drain old versions before removing their workers. A version mismatch leaves old jobs waiting. Restore backups into an isolated environment and rehearse a writer outage before admitting users.

### Reproduce the local tests

Use Linux with Docker, OpenSSL, curl and a virtual environment. Reserve loopback ports 18700–18704. The scripts create disposable containers. The load fixture accepts synthetic identities and must stay on loopback.

```bash
pip install '.[dev,postgres]'
uv tool install locust==2.48.0
bash scripts/cluster_failover.sh
DURATION=2h USERS=32 bash scripts/cluster_soak.sh
```

The failover drill waits for synchronous replication, kills its own database primary and promotes a standby. The load driver checks chat creation, run admission, SSE completion, exact history and deletion through Nginx. Its report directory includes request percentiles, errors and per-process resident memory samples. Repeat with your workflow and separate load hosts. These local tests cannot establish multi-zone reliability, an enterprise capacity limit or independent assurance.

## Three examples to try

1. Submit a job through one API process and read it through a second one using the same identity.
2. Restart an idle worker in staging. Check that the remaining worker can accept another request.
3. Repeat a completed submission with its original idempotency key. Verify a single logical action in your downstream records.
