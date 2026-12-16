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

## Private LAN

`db=conn` imports personal history across all local browsers. Arvadio prevents exposing that catalog on a network interface. You can retain the SQLite checkpointer and use a separate browser index.

1. Stop the app. Back up the checkpoint database and existing Arvadio index. Keep the original local entry point for personal history.
2. Keep the graph compiled with its existing durable saver in `main.py`. Create a second entry point named `lan.py` and omit `db`, `thread_ids` and `history="local"`.

```python
import arvadio
from main import app

arvadio.serve(
    app,
    title="Team assistant",
    history="browser",
    storage=".arvadio/lan-index.sqlite",
    share=False,
)
```

3. Start with `arvadio run lan.py --host 0.0.0.0 --no-share`. Use the full Network link on a trusted private network. Leave debug mode off. The invitation expires after an hour. A restart issues a new link.
4. Send a test message, restart with the same paths and reopen the new link in the same browser profile at the same address. The profile's chat should return. A fresh browser starts with its own empty list.

The checkpoint saver holds graph state. The new SQLite index associates chats with browser cookies. Clearing cookies loses that association. Existing personal chats stay private and are not automatically assigned to LAN users. For sensitive data, use separate databases, HTTPS and [authenticated deployment](/production/). Browser separation alone does not establish a person's identity. To move old threads to named accounts, verify ownership and implement an explicit migration in your application.

## Three examples to try

1. Start in the original project folder and find a thread you recognize.
2. Add a message, restart with the same connection and verify that the new turn appears once.
3. If the sidebar is empty, compare the absolute database path with the original process before creating more chats.

## What each database actually stores

When you call `arvadio.serve(app, db=conn)`, the connection must be the one already attached to the graph's saver. The personal catalog reads through that graph. Arvadio does not copy your messages into a second graph database.

| Question | Where the answer comes from |
| --- | --- |
| Which conversations appear in this sidebar? | The metadata store's chats rows filtered by owner |
| What did a checkpointed graph remember? | The graph's current state for configurable.thread_id |
| Which run is active? | The execution ID and status in the manager and run ledger |
| Which UI values were edited? | The saved component state and revision in metadata |
| Can the browser reconnect mid-answer? | The current partial and, with SQLite, recent sequence frames |

For an attached durable saver the default sidebar file lives under .arvadio. Its stem uses the first 16 hex characters of a SHA-256 digest of the resolved launch path. A personal index adds .local. Moving the script or changing the working directory can select a new file. Set an explicit storage path if you need a stable index. With no saver or an InMemorySaver the default metadata database is in memory. A persistent sidebar does not make an in-memory checkpointer durable.

### How existing IDs are found

The [discovery code](https://github.com/arvadio/arvadio/blob/main/src/arvadio/migration.py) checks for a SQLite checkpoints table, selects root checkpoints with an empty namespace, groups by thread ID and orders by the most recent row ID. Subgraph checkpoints do not become separate chats. Other savers use list or alist and their checkpoint timestamps. A custom thread_ids catalog can provide IDs when enumeration is unsupported.

A refresh reconciles the catalog with the saver. Selecting a chat reads the current snapshot and maps it to a display history. If a title exists but messages are absent, inspect the state keys and history_mapper. If the state exists but the sidebar is empty, compare the launch path, metadata path, browser profile and history mode before changing the saver. See [how a new thread is created](/runtime/).
