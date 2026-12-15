---
title: "Async database resources"
description: "Keep an async saver on the event loop that created its connection."
---
Keep an async saver on the event loop that created its connection.

## Run the example

Install the SQLite extra. Start the script, ask two questions in the same thread and check for **Saved turn 2**. Stop with Ctrl+C.

```python title="app.py"
"""Durable async graph with a dedicated resource loop."""

import asyncio
from concurrent.futures import Future
from pathlib import Path
from threading import Thread

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


async def respond(state):
    await asyncio.sleep(0.1)
    return {
        "messages": [("assistant", f"Saved turn {len(state['messages']) // 2 + 1}")]
    }


class Service:
    def __init__(self, path):
        self.ready = Future()
        self.thread = Thread(target=self.run, args=(path,), daemon=True)
        self.thread.start()
        self.graph, self.loop, self.stop = self.ready.result(timeout=15)

    def run(self, path):
        try:
            asyncio.run(self.serve_graph(path))
        except Exception as exc:
            if self.ready.done():
                raise
            self.ready.set_exception(exc)

    async def serve_graph(self, path):
        async with AsyncSqliteSaver.from_conn_string(str(path)) as saver:
            graph = (
                StateGraph(MessagesState)
                .add_node("respond", respond)
                .add_edge(START, "respond")
                .compile(checkpointer=saver)
            )
            stop = asyncio.Event()
            self.ready.set_result((graph, asyncio.get_running_loop(), stop))
            await stop.wait()

    def close(self):
        self.loop.call_soon_threadsafe(self.stop.set)
        self.thread.join(timeout=10)


def build():
    Path(".arvadio").mkdir(exist_ok=True)
    return Service(".arvadio/async.db")


if __name__ == "__main__":
    service = build()
    try:
        arvadio.serve(
            agent=service.graph,
            async_loop=service.loop,
            storage=".arvadio/async-index.db",
            allow_regenerate=True,
        )
    finally:
        service.close()
```

## Why keep a loop running?

The saver and graph execute on a dedicated background event loop. The server schedules streaming and checkpoint reads there. Creating the saver inside a short-lived asyncio.run block and then trying to reuse it can leave the connection attached to a closed loop.

The finally block closes the service when the server stops. Keep one process per in-memory service and validate your driver’s connection pool limits under load.

## Next steps

[Deployment](/deployment/) · [Troubleshooting](/troubleshooting/)
