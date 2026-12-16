"""Run from a source checkout with the dev extra and tiktoken installed."""

import json
import statistics
import time
from pathlib import Path

import tiktoken
from fastapi.testclient import TestClient

import arvadio
from examples.interactive import DemoModel

encoder = tiktoken.get_encoding("o200k_base")


def tokens(value):
    return len(
        encoder.encode(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
    )


calls = []


class Measured(DemoModel):
    def _generate(self, messages, *args, **kwargs):
        result = super()._generate(messages, *args, **kwargs)
        msg = result.generations[0].message
        calls.append(
            {
                "input": tokens([[m.type, m.content] for m in messages])
                + tokens(kwargs["tools"])
                if kwargs.get("tools")
                else tokens([[m.type, m.content] for m in messages]),
                "output": tokens([msg.content, msg.tool_calls]),
            }
        )
        return result


def measure():
    for mode in ["off", "components", "full"]:
        app = arvadio.serve(
            Measured(), asgi=True, generative_ui=mode, requests_per_minute=100
        )
        with TestClient(
            app,
            headers={
                "X-Arvadio": "1",
                "X-Arvadio-UI": "1.0",
                "X-Arvadio-Sandbox": "motion-v1",
            },
        ) as c:
            for prompt in [
                "hello",
                "loan calculator",
                "sales dashboard",
                "motion simulation",
            ]:
                times = []
                calls.clear()
                rendered = 0
                for _ in range(5):
                    tid = c.post("/api/chats").json()["id"]
                    start = time.perf_counter()
                    r = c.post(
                        "/api/run", json={"id": tid, "execution": "", "prompt": prompt}
                    )
                    r.raise_for_status()
                    c.get(
                        "/api/events", params={"id": tid, **r.json()}
                    ).raise_for_status()
                    row = c.get("/api/chat?id=" + tid).json()
                    assert row["status"] == "completed"
                    rendered += bool(row.get("surfaces"))
                    times.append((time.perf_counter() - start) * 1000)
                assert len(calls) == 5
                yield {
                    "mode": mode,
                    "prompt": prompt,
                    "requests": 5,
                    "surfaces": rendered,
                    "median_ms": round(statistics.median(times), 1),
                    "provider_cost_usd": 0,
                    **calls[0],
                }


if __name__ == "__main__":
    results = list(measure())
    Path("website/public/ui-measurements.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
    for item in results:
        print(*item.values())
