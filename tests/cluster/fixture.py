"""Local load-test fixture only. Never deploy its synthetic identity."""

import os
import time

import arvadio


def resolve(tenant, subject):
    return arvadio.Principal(tenant, subject)


def identity(request):
    return resolve("lab", request.headers.get("x-test-user", "one"))


def respond(prompt):
    for chunk in ("sample ", prompt):
        time.sleep(2 if prompt == "slow" else 0.05)
        yield chunk


def create():
    return arvadio.serve(
        respond,
        asgi=True,
        storage=os.environ["ARVADIO_TEST_POSTGRES"],
        production=arvadio.Production(
            identity,
            lambda *_: True,
            "lab-v1",
            resolve=resolve,
            max_attempts=2,
            lease_seconds=int(os.getenv("ARVADIO_TEST_LEASE", "30")),
            worker_mode=os.environ["ARVADIO_ROLE"],
            tenant_limit=200,
        ),
        max_workers=200,
        requests_per_minute=1000,
    )
