"""Small headless client. The caller provides the authenticated HTTP client."""

from typing import Any
from uuid import uuid4

import httpx


class Chat:
    def __init__(self, client: httpx.Client):
        self.client = client
        client.headers["X-Arvadio"] = "1"

    def create(self) -> str:
        return self.client.post("api/chats").raise_for_status().json()["id"]

    def submit(
        self,
        thread: str,
        prompt: str,
        execution: str = "",
        *,
        request_key: str | None = None,
    ) -> str:
        response = self.client.post(
            "api/run",
            json={"id": thread, "prompt": prompt, "execution": execution},
            headers={"Idempotency-Key": request_key or uuid4().hex},
        )
        return response.raise_for_status().json()["execution"]

    def read(self, thread: str) -> dict[str, Any]:
        return (
            self.client.get("api/chat", params={"id": thread}).raise_for_status().json()
        )

    def stop(self, thread: str, execution: str) -> None:
        self.client.post(
            "api/stop", json={"id": thread, "execution": execution}
        ).raise_for_status()
