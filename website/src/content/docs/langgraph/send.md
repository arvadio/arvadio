---
title: "Fan-out with Send"
description: Use LangGraph Send to check multiple inventory items in parallel and combine the results in Arvadio.
---
Check an arbitrary list of SKUs in parallel. Each worker sees one SKU and returns a single record for the reducer.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
import operator
from typing import Annotated
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.types import Send

class Batch(MessagesState):
    results: Annotated[list[str], operator.add]

def dispatch(state):
    items = state["messages"][-1].text.split(",")[:20]
    return [Send("lookup", {"sku": x.strip().upper()}) for x in items]

def lookup(item):
    sku = item["sku"]
    stock = {"A10": 3, "B20": 0}
    return {"results": [f"{sku}: {stock.get(sku, 'unknown')}"]}

def report(state):
    return {"messages": [("assistant", "\n\n".join(sorted(state["results"])))]}

graph = StateGraph(Batch)
graph.add_conditional_edges(START, dispatch)
graph.add_node("lookup", lookup)
graph.add_node("report", report)
graph.add_edge("lookup", "report")
app = graph.compile()
```



## 2. Submit several SKUs at once

The suggestion sends a single comma-separated message. Your graph splits the IDs and gathers the results into one answer. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Stock check", suggestions=["A10, B20, C30"])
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

Select the starter. The answer distinguishes three available units, zero units and an unknown SKU.

## Before deployment

This independent batch reads up to 20 items. Bound concurrency and request sizes for a live inventory service. Reset per-turn results if adding a checkpointer, or old records will accumulate.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Enter A10 to run one stock lookup.
2. Enter A10, B20. Compare three units for A10 with zero for B20.
3. Reverse the inputs. Compare quantities by product ID so completion order cannot change the meaning.
