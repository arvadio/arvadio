---
title: "Custom state and reducers"
description: "Keep an existing business schema by mapping the user prompt into state and mapping the saved state back to chat rows."
---
Keep an existing business schema by mapping the user prompt into state and mapping the saved state back to chat rows.

## Run the example

Send `Check my invoice`, then `Where is my order?`. The same conversation should show **Billing** and **Support**.

```python title="app.py"
"""Adapt a business workflow with its own state fields."""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, StateGraph

import arvadio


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


if __name__ == "__main__":
    arvadio.serve(
        agent=build(),
        input_mapper=to_state,
        history_mapper=history,
        stream=False,
        title="Ticket routing",
    )
```

## Keep the transcript stable

The input mapper translates one prompt. The history mapper reads the complete public transcript, including older turns. A graph can pause after a user message but before its response. The length check keeps that unmatched question visible. Return only user and assistant roles with string content.

Use stream=False if live model tokens contain internal work or differ from the mapped answer. Graph regeneration is disabled for custom state adapters.

## Next steps

[Routing](/langgraph/routing/) · [Python API](/reference/)
