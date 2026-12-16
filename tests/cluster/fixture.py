"""Local load-test fixture only. Never deploy its synthetic identity."""

import os
import time
from pathlib import Path

import arvadio


def resolve(tenant, subject):
    return arvadio.Principal(tenant, subject)


def identity(request):
    return resolve("lab", request.headers.get("x-test-user", "one"))


def respond(prompt):
    if os.getenv("MODEL_DIR") and prompt.startswith("model:"):
        yield from generate(prompt.removeprefix("model:"))
        return
    for chunk in ("sample ", prompt):
        time.sleep(2 if prompt == "slow" else 0.05)
        yield chunk


def create():
    global generate
    if os.getenv("MODEL_DIR") and os.environ["ARVADIO_ROLE"] == "worker":
        from scripts.inference_benchmark import load_model

        generate = load_model(Path(os.environ["MODEL_DIR"]))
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
