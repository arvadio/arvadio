---
title: Reopen existing conversations
description: Connect an existing SQLite checkpointer without copying messages or changing thread IDs.
---
If your application already exports `app` and `conn`, skip to step 2. Run from the original working directory. Opening a relative SQLite path from a different folder can create an empty database.

:::caution[Personal databases only]
Every browser reaching a personal history server can see all discoverable threads. Use it on a private computer with a database that belongs to one person. Keep it off networks, tunnels and reverse proxies.
:::

## 1. Check the LangGraph connection

Install the [SQLite extra](/installation/). For a new project, the following graph keeps an ongoing list of handover notes. For an existing project, retain its schema and compiled graph. Do not attach this demonstration graph to an unrelated database.

```python title="main.py"
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

conn = sqlite3.connect("handover.db", check_same_thread=False)

def summarize(state):
    notes = [m.text for m in state["messages"] if m.type == "human"]
    return {"messages": [("assistant", "\n".join(f"- {note}" for note in notes))]}

builder = StateGraph(MessagesState)
builder.add_node("chat", summarize)
builder.add_edge(START, "chat")
app = builder.compile(checkpointer=SqliteSaver(conn))
```

Check the active filename locally with `print(conn.execute("PRAGMA database_list").fetchall())`. Verify that it points at your original file.

## 2. Connect Arvadio

```python title="app.py"
import arvadio
from main import app, conn

arvadio.serve(app, db=conn, title="My Chatbot", stream_nodes=["chat"])
```

## 3. Resume a thread

Run `uv run arvadio run app.py --no-share`. Select an earlier title in the sidebar and send a follow-up. Arvadio passes the original thread ID to the graph. Omit `stream_nodes` if your graph uses different node names. The refresh control discovers threads created outside the app.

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
