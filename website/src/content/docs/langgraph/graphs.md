---
title: "State graphs and messages"
description: Compile a LangGraph workflow with conversation memory and connect it to Arvadio for team shift handovers.
---
Keep a running handover for an operations team. Each message adds a note. The graph reconstructs the checklist from earlier user messages in the same thread.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def collect(state):
    notes = [m.text for m in state["messages"] if m.type == "human"]
    summary = "## Shift handover\n\n" + "\n".join(f"- {n}" for n in notes)
    return {"messages": [("assistant", summary)]}

builder = StateGraph(MessagesState)
builder.add_node("collect", collect)
builder.add_edge(START, "collect")
app = builder.compile(checkpointer=InMemorySaver())
```

You can call the compiled graph directly. Supply a thread ID when the graph has a saver.

```python
from main import app
result = app.invoke(
    {"messages": [("user", "Check dock 3")]},
    {"configurable": {"thread_id": "trial-shift"}},
)
print(result["messages"][-1].text)
```

## 2. Keep notes in the same chat

The compiled graph already has a checkpointer. Reuse it across messages so the second note can appear alongside the first. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Shift handover", placeholder="Add an update")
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

Enter `Carrier pickup moved to 16:00` and then `Check dock 3`. The second response should contain both notes. Choose **New chat** to start a separate handover.

## Before deployment

MessagesState appends updates by ID. Return only the latest assistant message. Without a saver, the graph cannot read prior notes. InMemorySaver loses state when Python exits. Bound the number of notes or compact long histories to control checkpoint size.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Enter shipping. Look for a Shift handover heading and one bullet.
2. Try “Call supplier by noon”. Check that the deadline survives formatting.
3. Start a new thread with a second task. Check whether the node uses only the latest input before adding a running summary.
