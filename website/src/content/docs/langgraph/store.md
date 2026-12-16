---
title: "Cross-thread memory"
description: Share a glossary across LangGraph conversations while keeping thread checkpoints separate.
---
Keep a project glossary available across conversations. A store holds approved definitions while a checkpointer keeps the messages of each chat.

This example runs locally without a model account.

## 1. Build with LangGraph

Save the workflow in `main.py`. If your project already exposes an equivalent component, keep your implementation and skip to the connection step.

```python title="main.py"
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import InMemorySaver

store = InMemoryStore()
store.put(("glossary",), "sla", {"meaning": "Service level agreement"})

def lookup(state: MessagesState, runtime: Runtime):
    key = state["messages"][-1].text.strip().lower()
    item = runtime.store.get(("glossary",), key)
    text = item.value["meaning"] if item else "No approved definition."
    return {"messages": [("assistant", text)]}

builder = StateGraph(MessagesState)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
app = builder.compile(store=store, checkpointer=InMemorySaver())
```



## 2. Connect Arvadio

Create `app.py` in the same directory. This file owns the browser interface and imports the workflow.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Team glossary", suggestions=["SLA"])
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

Ask for `SLA` in two different chats. Both resolve the same term without sharing message histories.

## Before deployment

The example namespace is a public team glossary. Scope private namespaces to a trusted server-side identity. Replace InMemoryStore with a durable store for data that must survive a restart.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)
