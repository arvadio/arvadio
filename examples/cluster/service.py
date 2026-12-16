"""Read-only runbook search. Mount a JSON directory from your identity system."""

import json
import os
from pathlib import Path

import arvadio

OPERATIONS = {
    "GET /api/config",
    "GET /api/chats",
    "POST /api/chats",
    "GET /api/chat",
    "PATCH /api/chat",
    "POST /api/run",
    "POST /api/stop",
    "GET /api/events",
    "GET /api/export",
    "GET /api/usage",
}


def member(tenant, subject):
    directory = json.loads(Path("/etc/arvadio/members.json").read_text())
    users = directory.get(tenant, [])
    if isinstance(users, list) and subject in users:
        return arvadio.Principal(tenant, subject)
    return None


def runbook(prompt):
    topics = {
        "backup": "Restore the snapshot into an isolated database and compare record counts.",
        "latency": "Compare queue age, provider latency and database response time.",
        "failover": "Confirm the old writer is offline before promoting a replica.",
    }
    return topics.get(prompt.strip().lower(), "Choose backup, latency or failover.")


def factory():
    verify = arvadio.oidc_identity(
        os.environ["ISSUER"], os.environ["AUDIENCE"], os.environ["JWKS_URL"]
    )

    def authenticate(request):
        user = verify(request)
        return user and member(user.tenant, user.subject)

    return arvadio.serve(
        runbook,
        title="Operations runbook",
        asgi=True,
        storage=os.environ["DATABASE_URL"],
        production=arvadio.Production(
            authenticate,
            lambda _, action: action in OPERATIONS,
            "runbook-v1",
            resolve=member,
            worker_mode=os.environ["ARVADIO_ROLE"],
            lease_seconds=30,
            max_attempts=2,
        ),
    )
