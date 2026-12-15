---
title: Continue older conversations
description: Load existing threads from a LangGraph checkpointer.
---
For a personal database, start with a new file before pointing your graph at existing conversations. Install the SQLite extra below and run `uv run arvadio run app.py`. This example uses a dedicated file named sandbox.db. Send a message, restart and reopen the chat.

```python title="app.py"
import sqlite3
import arvadio
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.checkpoint.sqlite import SqliteSaver

conn = sqlite3.connect("sandbox.db", check_same_thread=False)
builder = StateGraph(MessagesState)
builder.add_node("chat", lambda state: {"messages": [("assistant", "Saved.")]})
builder.add_edge(START, "chat")
app = builder.compile(checkpointer=SqliteSaver(conn))
arvadio.serve(app, db=conn, storage=".arvadio/sandbox.sqlite")
```

## Open your existing SQLite chat

Run from the folder containing the original database. A relative SQLite path is resolved from the working directory. Opening the same filename from another folder can create an empty database.

```bash
uv add "arvadio[sqlite] @ git+https://github.com/arvadio/arvadio.git@main"
```

If `main.py` already exports your compiled graph and SQLite connection, leave them in place. Create this file alongside it.

```python title="app.py with your existing main.py"
import arvadio
from main import app, conn

arvadio.serve(
    agent=app, db=conn, title="My Chatbot",
    description="How can I help you today?",
    stream_nodes=["chat"],
)
```

Run `uv run arvadio run app.py`. Use your own node name or omit the node filter. The original connection must allow worker threads. Open it with `sqlite3.connect("chatbot.db", check_same_thread=False)`. Use a single saver for reads and writes.

**Only use this with your own database on a private computer.** Passing `db` or `history="local"` makes all discoverable threads available to every local browser that can reach the server. This mode has no browser claim. Never expose it through a tunnel or reverse proxy.

## Pick a history mode

- **Personal** — `history="local"` finds the graph's saver directly. Equivalent to `db="auto"`. You can also pass the saver object. Refresh the sidebar to discover conversations added elsewhere.
- **Browser** — omit both settings. A browser cookie selects its sidebar. Existing unindexed conversations stay private. Use this mode on shared databases. It is not account authentication.
- **Temporary** — compile with `InMemorySaver()`. The graph state disappears on restart. Leave storage unset so the sidebar disappears too.

Arvadio uses the original thread ID for subsequent turns. It stores titles, pins, execution state and incomplete replies separately in `.arvadio/`. Removing a conversation hides it from that sidebar. It does not delete the graph checkpoints. Use a different `storage` path for each graph and database.

## PostgreSQL, MongoDB and custom stores

Compile your graph using the saver supplied by your database integration, complete any provider setup and keep its connection alive. Use the same call for both databases.

```python
arvadio.serve(agent=app, history="local", storage=".arvadio/personal.sqlite")
```

Synchronous savers need `list(None)` to enumerate root threads. Asynchronous savers need `alist(None)` and a running background event loop passed as `async_loop`. A large database may contain thousands of checkpoints per conversation. To avoid scanning every checkpoint, provide a function returning unique thread IDs, oldest first, from your own indexed catalog.

```python
arvadio.serve(agent=app, history="local", thread_ids=list_my_thread_ids)
```

This interface requires a compatible LangGraph saver. An arbitrary database URL or non-LangGraph table needs an application adapter. Missing checkpoints, overwritten files and expired memory sessions cannot be recovered from the sidebar.
