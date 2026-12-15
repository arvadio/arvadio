---
title: "Checkpointers and stores"
description: "Keep messages through a server restart by compiling the graph with a durable checkpointer."
---
Keep messages through a server restart by compiling the graph with a durable checkpointer.

## Run the example

Install the [SQLite extra](/chat-history/) and use a dedicated personal database. Send one message. Restart in the same directory, select the conversation and send a second message. It should report **Turn 2**.

```python title="app.py"
import arvadio
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

def reply(state):
    count = sum(m.type == "human" for m in state["messages"])
    return {"messages": [("assistant", f"Turn {count}")]}

builder = StateGraph(MessagesState)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
conn = sqlite3.connect("turns.db", check_same_thread=False)
app = builder.compile(checkpointer=SqliteSaver(conn))
arvadio.serve(app, db=conn, title="Turn counter")
```

## Match storage to scope

| Data | Where it lives | Lifetime |
| --- | --- | --- |
| Thread state | InMemorySaver | Server process |
| Durable thread state | SQLite or another durable checkpointer | Until the storage system removes it |
| Cross-thread preferences | A LangGraph store used by your nodes | Determined by the store |
| Chat titles and pins | Arvadio index | In memory or a configured file |

A graph store does not replace a checkpointer. Use a stable namespace and enforce authorization inside your application when reading shared memory. For PostgreSQL or MongoDB, configure the provider saver first and supply the compiled graph. Validate discovery and resume with a staging database.

## Next steps

[Existing databases](/chat-history/) · [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
