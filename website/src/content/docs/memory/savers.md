---
title: "Checkpointers and stores"
description: Save LangGraph conversations across restarts with SQLite and learn how to choose a checkpointer.
---
Preserve a shift handover through a process restart using the same message reducer and a durable database.

This example runs locally without a model account. Install the [SQLite extra](/installation/).

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from langgraph.graph import START, MessagesState, StateGraph
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

def collect(state):
    notes = [m.text for m in state["messages"] if m.type == "human"]
    summary = "## Shift handover\n\n" + "\n".join(f"- {n}" for n in notes)
    return {"messages": [("assistant", summary)]}

builder = StateGraph(MessagesState)
builder.add_node("collect", collect)
builder.add_edge(START, "collect")
conn = sqlite3.connect("shift.db", check_same_thread=False)
app = builder.compile(checkpointer=SqliteSaver(conn))
```



## 2. Reconnect to the original database

Pass the connection already used by the graph as `db`. The `storage` path holds Arvadio metadata. Keep both paths consistent across restarts. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app, conn

arvadio.serve(app, db=conn, title="Shift handover", storage=".arvadio/shift.sqlite")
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

Enter an update, stop the server and restart it from the same working directory. Open the original thread and add another note. Verify both updates appear.

## Before deployment

Use this personal mode only for a private database on your own computer. Every local browser can access all discoverable conversations. The SQLite checkpointer stores graph state. Arvadio’s index holds titles, pins and execution metadata. Cross-thread memory belongs in a separate LangGraph store.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send a distinctive phrase and copy the thread ID locally.
2. Restart with the same database and open that thread. Verify that the phrase is still present.
3. Start a separate thread and confirm its state begins empty despite sharing the database.
