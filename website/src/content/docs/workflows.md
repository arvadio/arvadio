---
title: "Interrupts and human approval"
description: Pause a LangGraph workflow for human review, collect decisions in Arvadio and resume from a checkpoint.
---
An editor checks a proposed publication before assigning an edition number. Both decisions are saved in the same graph run.

This example runs locally without a model account.

## 1. Build with LangGraph

Save the workflow in `main.py`. If your project already exposes an equivalent component, keep your implementation and skip to the connection step.

```python title="main.py"
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt



def build():
    def review(state):
        choice = interrupt(
            {
                "question": "Publish this draft?",
                "details": state["messages"][-1].text,
                "choices": ["Approve", "Reject"],
            }
        )
        if choice == "Reject":
            return {"messages": [("assistant", "Rejected")]}
        details = interrupt(
            {
                "question": "Provide the edition as JSON",
                "format": "json",
                "example": {"edition": 2},
            }
        )
        return {"messages": [("assistant", f"{choice} · {details}")]}

    return (
        StateGraph(MessagesState)
        .add_node("review", review)
        .add_edge(START, "review")
        .compile(checkpointer=InMemorySaver())
    )
```



## 2. Connect Arvadio

Create `app.py` in the same directory. This file owns the browser interface and imports the workflow.

```python title="app.py"
import arvadio
from main import build

arvadio.serve(agent=build(), description="Enter a draft for review.")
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

Submit `Publish the June policy update`. Choose Approve and submit `{"edition": 2}`. Try another draft and choose Reject. This workflow records a decision without publishing documents.

## Before deployment

An interrupted node can run again from the beginning. Keep external writes after approval and give each operation an idempotency key. Check the reviewer’s permissions in your own backend. Use a durable saver when reviews may span restarts.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)
