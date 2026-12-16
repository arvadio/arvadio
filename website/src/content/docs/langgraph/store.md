---
title: "Cross-thread memory"
description: Share a glossary across LangGraph conversations while keeping thread checkpoints separate.
---
Keep a project glossary available across conversations. A store holds approved definitions while a checkpointer keeps the messages of each chat.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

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



## 2. Look up a shared term

Start with the suggested `SLA` query. Open a new chat and repeat it to see which data lives in the shared glossary. Save `app.py` beside `main.py`.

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

## Three examples to try

1. Enter SLA to look up Service level agreement.
2. Start a new chat and ask for SLA again. The shared glossary still answers.
3. Add a second term to the seed data and restart. Verify that both threads can use public terms without sharing private turns.
