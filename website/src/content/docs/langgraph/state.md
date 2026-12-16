---
title: "Custom state and reducers"
description: Map custom LangGraph state to Arvadio chat messages without changing your support ticket schema.
---
Route help desk tickets without changing an existing state schema. The workflow stores two lists. Arvadio adapts them into a transcript.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
"""Adapt a business workflow with its own state fields."""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, StateGraph



class Ticket(TypedDict):
    requests: Annotated[list[str], operator.add]
    results: Annotated[list[str], operator.add]


def classify(state):
    text = state["requests"][-1].lower()
    return {"results": ["Billing" if "invoice" in text else "Support"]}


def to_state(prompt):
    return {"requests": [prompt]}


def history(state):
    rows = []
    for index, question in enumerate(state.get("requests", [])):
        rows.append(("user", question))
        if index < len(state.get("results", [])):
            rows.append(("assistant", state["results"][index]))
    return rows


def build():
    return (
        StateGraph(Ticket)
        .add_node("classify", classify)
        .add_edge(START, "classify")
        .compile(checkpointer=InMemorySaver())
    )
```



## 2. Translate between tickets and chat

Use `input_mapper` for the incoming ticket and `history_mapper` to turn saved classifications back into chat messages. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import build, to_state, history

arvadio.serve(
    agent=build(),
    input_mapper=to_state,
    history_mapper=history,
    stream=False,
    title="Ticket routing",
)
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

Enter `Please correct my invoice`, then `My parcel is missing`. Expect Billing followed by Support.

## Before deployment

A reducer appends each new request and classification. The history mapper handles an unmatched question while the graph is paused. Return only public user and assistant rows. Turn off live streaming if intermediate model output includes private routing details.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send invoice. The first result should be Billing.
2. Send a shipping question. Expect Support and check that the earlier pair remains visible.
3. Open a new thread and submit a third request. Confirm that its first result aligns with its first input.
