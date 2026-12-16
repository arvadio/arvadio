"""Exercise the loopback-only fixture, including SSE and the saved transcript."""

import json
import os
from pathlib import Path
from uuid import uuid4

from locust import HttpUser, between, task

references = []
if os.getenv("MODEL_DIR"):
    for line in Path(os.environ["INFERENCE_RESULTS"]).read_text().splitlines():
        row = json.loads(line)
        if row["method"] == "Arvadio" and row["trial"] > 0:
            references.append((row["prompt"], row["text"]))
    if not references:
        raise ValueError("Run the inference comparison first.")


class Reader(HttpUser):
    wait_time = between(6, 10)

    def on_start(self):
        self.client.verify = os.environ["ARVADIO_TEST_CA"]
        self.client.headers.update({"X-Arvadio": "1", "X-Test-User": uuid4().hex})

    @task
    def ask(self):
        created = self.client.post("/api/chats", timeout=15)
        if created.status_code != 200:
            return
        tid = created.json()["id"]
        key = uuid4().hex
        prompt, expected = key, "sample " + key
        inference = (
            references and int(key[:8], 16) % int(os.getenv("MODEL_EVERY", "20")) == 0
        )
        if inference:
            question, expected = references[int(key[-8:], 16) % len(references)]
            prompt = "model:" + question
        run = self.client.post(
            "/api/run",
            json={"id": tid, "execution": "", "prompt": prompt},
            headers={"Idempotency-Key": key},
            timeout=15,
        )
        if run.status_code != 200:
            return
        with self.client.get(
            "/api/events",
            params={"id": tid, **run.json()},
            name="SSE-model" if inference else "SSE",
            catch_response=True,
            timeout=45,
        ) as response:
            if response.status_code != 200 or '"done":true' not in response.text:
                response.failure("Missing terminal event")
                return
        with self.client.get(
            "/api/chat",
            params={"id": tid},
            name="history",
            catch_response=True,
            timeout=15,
        ) as response:
            if response.status_code != 200 or response.json().get("history") != [
                ["user", prompt],
                ["assistant", expected],
            ]:
                status = (
                    response.json().get("status")
                    if response.status_code == 200
                    else response.status_code
                )
                response.failure(f"Transcript check failed ({status})")
        self.client.delete("/api/chat", params={"id": tid}, name="cleanup", timeout=15)
