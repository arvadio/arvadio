---
title: "Checkpoint recovery and replay"
description: Replay a saved LangGraph draft step in Arvadio and learn which operations are safe to repeat.
---
Replay a repeatable final draft step from the saved user input without duplicating an external write.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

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



## 2. Offer a second draft

Enable `allow_regenerate` for this repeatable drafting step. Check that a new draft starts from the original request. Save `app.py` beside `main.py`.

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

## Three examples to try

1. Generate a draft for Warehouse schedule and regenerate it. A fixed template produces the same text.
2. Change the subject in a new turn. Check that regeneration uses the most recent eligible prompt.
3. Open a new chat before entering a message. There is no previous checkpoint to regenerate.
