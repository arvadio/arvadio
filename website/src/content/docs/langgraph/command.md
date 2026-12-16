---
title: "Dynamic routing with Command"
description: Route billing and shipping questions with LangGraph Command and update state in the same step.
---
Dispatch customer requests to a billing or shipping queue in one step. Command records the chosen route and selects the next node together.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from typing import Literal
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.types import Command

class Case(MessagesState):
    queue: str

def route(state: Case) -> Command[Literal["billing", "logistics"]]:
    text = state["messages"][-1].text.lower()
    if "invoice" in text:
        return Command(update={"queue": "Billing"}, goto="billing")
    return Command(update={"queue": "Order support"}, goto="logistics")

def receipt(state):
    return {"messages": [("assistant", f"Suggested queue: {state['queue']}")]}

graph = StateGraph(Case)
graph.add_node("route", route)
graph.add_node("billing", receipt)
graph.add_node("logistics", receipt)
graph.add_edge(START, "route")
app = graph.compile()
```



## 2. Name each destination

Use graph node IDs as the keys in `agent_names`. Give the billing and delivery branches labels a support agent would recognize. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Dispatch", agent_names={
    "billing": "Billing review", "logistics": "Order review"
})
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

Ask about an invoice and then a delivery. Verify that only the selected branch appears in Activity for each run.

## Before deployment

Avoid adding an unconditional edge out of the same routing node. Static edges can execute alongside Command destinations. This workflow suggests a queue without writing to a ticket system.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Enter invoice and check that Activity shows Billing.
2. Enter delivery and inspect the shipping branch.
3. Enter “invoice for a delivery”. Inspect which condition wins and decide whether mixed requests need a separate queue.
