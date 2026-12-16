"""Exercise the loopback-only fixture, including SSE and the saved transcript."""

import os
from uuid import uuid4

from locust import HttpUser, between, task


class Reader(HttpUser):
    wait_time = between(6, 10)

    def on_start(self):
        self.client.verify = os.environ["ARVADIO_TEST_CA"]
        self.client.headers.update({"X-Arvadio": "1", "X-Test-User": uuid4().hex})

    @task
    def ask(self):
        created = self.client.post("/api/chats", timeout=15)
        if not created.ok:
            return
        tid = created.json()["id"]
        key = uuid4().hex
        run = self.client.post(
            "/api/run",
            json={"id": tid, "execution": "", "prompt": key},
            headers={"Idempotency-Key": key},
            timeout=15,
        )
        if not run.ok:
            return
        with self.client.get(
            "/api/events",
            params={"id": tid, **run.json()},
            name="SSE",
            catch_response=True,
            timeout=45,
        ) as response:
            if not response.ok or '"done":true' not in response.text:
                response.failure("Missing terminal event")
                return
        with self.client.get(
            "/api/chat",
            params={"id": tid},
            name="history",
            catch_response=True,
            timeout=15,
        ) as response:
            if not response.ok or response.json().get("history") != [
                ["user", key],
                ["assistant", "sample " + key],
            ]:
                status = (
                    response.json().get("status")
                    if response.ok
                    else response.status_code
                )
                response.failure(f"Transcript check failed ({status})")
        self.client.delete("/api/chat", params={"id": tid}, name="cleanup", timeout=15)
