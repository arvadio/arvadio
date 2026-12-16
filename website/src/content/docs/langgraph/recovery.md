---
title: "Checkpoint recovery and replay"
description: Replay a saved LangGraph draft step in Arvadio and learn which operations are safe to repeat.
---
Replay a repeatable final draft step from the saved user input without duplicating an external write.

This example runs locally without a model account.

## 1. Build with LangGraph

Save the workflow in `main.py`. If your project already exposes an equivalent component, keep your implementation and skip to the connection step.

```python title="main.py"
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def draft(state):
    topic = state["messages"][-1].text
    return {"messages": [("assistant", f"Subject: {topic}\n\nPlease review the attached plan.")]}

builder = StateGraph(MessagesState)
builder.add_node("draft", draft)
builder.add_edge(START, "draft")
app = builder.compile(checkpointer=InMemorySaver())
```



## 2. Connect Arvadio

Create `app.py` in the same directory. This file owns the browser interface and imports the workflow.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Draft review", allow_regenerate=True)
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

Send `Warehouse schedule` and click Regenerate. This deterministic example returns the same draft. A sampling model may produce a different answer.

## Before deployment

Regeneration requires an eligible checkpoint immediately following a human turn. Use a durable saver for restart recovery. Resuming a pending step, regenerating an answer and continuing a truncated answer are distinct operations. Arvadio does not expose a full checkpoint time-travel editor.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)
