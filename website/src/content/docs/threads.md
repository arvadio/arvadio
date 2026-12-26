---
title: "Threads and chat history"
description: "Separate the conversation picker from the memory used by your agent."
---
Separate the conversation picker from the memory used by your agent.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, threads=True, history="browser")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **First**, then **Second**. Start another chat, then reopen the first and send **Third**. Its counter should reach 3. Change `threads` to `False` and restart. The chat picker disappears.

## How it works

The default `threads=True` exposes the picker. A new thread gets its own identifier. Reopening a thread reuses its identity for subsequent graph turns. Hiding navigation does not delete messages, disable the checkpointer or anonymize stored data. Browser history scopes access by browser identity. It is separate from the graph’s state.

## If it fails

A different browser profile, origin or cleared site data can change the visible list. Check the original profile first. An in-memory saver also loses graph state when Python exits.

## Next steps

[Persistence and storage](/persistence/) · [Reopen old SQLite threads](/chat-history/)
