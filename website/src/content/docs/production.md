---
title: Deploy on one host
description: Connect a FastAPI service to an identity provider, protect a mounted chat app and verify storage and readiness.
---
**Arvadio 0.10.0 · single host.** Evaluate this profile in staging. The class named `Production` enables stricter validation. Deployers remain responsible for their threat model, service objectives and release decision.

## Choose a profile

| Profile | Arvadio provides | You supply |
| --- | --- | --- |
| Local experiment | Private loopback launcher in 0.9, browser sidebar, optional local history | Trusted computer and sample data |
| Private pilot | Identity callback, policy, SQLite admission and replay, [mounted example](/support-desk/) | Trusted HTTPS proxy, SSO, authorized data access, backup and monitoring |
| Shared customers | Owner and tenant keys, tenant concurrency limit | Independent review, per-customer cost enforcement and scoped retrieval. Prefer separate deployments. |
| Multi-host or regulated | [Design and limits](/distributed/) | External coordination, domain review and evidence. Unsupported as a turnkey deployment. |

## Start with the private interface

This offline smoke test runs on 0.8 or 0.9. Keep this launcher off shared endpoints.

```python title="app.py"
import arvadio

def answer(text):
    return "Support received your request."

arvadio.serve(answer, share=False, title="Support desk")
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Then replace the launcher with a mounted service. Install `python -m pip install 'arvadio[oidc]==0.10.0'` or `uv add 'arvadio[oidc]==0.10.0'` in your service environment.

```python title="server.py"
import os
import arvadio
from fastapi import FastAPI

def answer(text):
    user = arvadio.current_principal()
    return f"Signed in to {user.tenant}"

def authorize(user, operation):
    return "support" in user.roles and operation in {
        "GET /api/config", "GET /api/chats", "POST /api/chats",
        "GET /api/chat", "POST /api/run", "GET /api/events", "POST /api/stop"
    }

policy = arvadio.Production(
    authenticate=arvadio.oidc_identity(
        os.environ["OIDC_ISSUER"], os.environ["OIDC_AUDIENCE"],
        os.environ["OIDC_JWKS"],
    ),
    authorize=authorize, graph_version="support-v1",
)
ui = arvadio.create_app(answer, storage="records.sqlite", production=policy)

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifecycle(app):
    async with ui.router.lifespan_context(ui):
        yield

api = FastAPI(lifespan=lifecycle)
api.mount("/assistant", ui)
```

Run `uvicorn server:api --host 127.0.0.1 --port 8501` behind a same-origin HTTPS gateway. Preserve the trailing slash in `/assistant/`. The gateway authenticates browsers and sends a signed RS256 bearer access token on each upstream request. Set a fixed HTTPS issuer, audience and keys URL. Required claims include `sub`, `tenant_id`, `exp` and `iat`. Roles must be an array. For other identity providers return a verified `Principal` from a synchronous callback. Do not derive identity from request parameters.

## Verify before admitting traffic

1. Restrict the upstream listener and trust only the gateway address for forwarded scheme headers. Preserve the public Host. Keep CORS same-origin. Enforce secure, HttpOnly session cookies and CSRF protection at the gateway.
2. Check `/assistant/ready`. An unsigned HTTPS request to `/assistant/api/config` with `X-Arvadio: 1` should return 401. A signed request without permission should return 403. A different owner should see an empty sidebar.
3. Use a distinct database and checkpointer namespace per app and graph family. Validate graph version changes in staging. Use one process initially and test restore before launch.
4. Require a `scan(user, file)` hook for file mappers. Return True only for approved content. Isolate document parsing and limit CPU, page count and outbound connections. Keep long-lived objects in private application storage with audited, authorized access.

The framework rejects production with personal imports, in-memory metadata, JSON metadata, in-memory graphs, missing graph checkpointers or debug. Custom savers must actually persist. Use the [complete working project](/support-desk/) to test approvals and cleanup.

## Three examples to try

1. Sign in with a staging account and create a test conversation.
2. Sign in independently with a second test account. Verify that its sidebar contains only its own threads.
3. Restart the service with the same persistent storage and reopen the first conversation as its owner.
