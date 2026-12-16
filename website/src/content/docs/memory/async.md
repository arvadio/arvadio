---
title: "Async database resources"
description: Keep an asynchronous SQLite checkpointer on its own event loop while serving a LangGraph app with Arvadio.
---
Keep an async SQLite saver on its original event loop. The service initializes the graph once, handles requests and closes the connection at shutdown.

This example runs locally without a model account. Install the [SQLite extra](/installation/).

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
"""Durable async graph with a dedicated resource loop."""

import asyncio
from concurrent.futures import Future
from pathlib import Path
from threading import Thread

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import START, MessagesState, StateGraph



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
```



## 2. Keep the database loop alive

Create the service once, pass its loop with `async_loop` and close it in `finally` so shutdown releases the database connection. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import build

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

## 3. Check the result

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv environment**

```bash
uv run arvadio run app.py --no-share
```

Send two messages in one chat. Expect Saved turn 2. Stop with Ctrl+C to close the worker loop.

## Before deployment

Keep the connection open for the full server lifetime. A short-lived asyncio.run call may close the loop before Arvadio reads the next checkpoint. Size the driver connection pool for the maximum concurrent runs.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send a first message and check the initial turn count.
2. Send another in the same thread. Expect Saved turn 2.
3. Create a new chat and verify that its counter starts independently before shutting down with Ctrl+C.
