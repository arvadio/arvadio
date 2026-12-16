---
title: "Typed tools and progress"
description: Call a LangChain tool from a graph to look up delivery estimates and show the result in Arvadio.
---
Return a delivery estimate from an approved service-level table. The graph calls a tool deterministically, so a model cannot choose an unsupported service.

This example runs locally without a model account.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from langchain_core.tools import tool
from langgraph.config import get_stream_writer
from langgraph.graph import START, MessagesState, StateGraph

@tool
def transit(service: str) -> str:
    """Look up business days for a shipping service."""
    terms = {"standard": "3–5 business days", "express": "1–2 business days"}
    return terms.get(service.strip().lower(), "Choose standard or express.")

def estimate(state):
    get_stream_writer()({"type": "status", "message": "Checking shipping terms"})
    result = transit.invoke({"service": state["messages"][-1].text})
    return {"messages": [("assistant", result)]}

builder = StateGraph(MessagesState)
builder.add_node("estimate", estimate)
builder.add_edge(START, "estimate")
app = builder.compile()
```



## 2. Offer delivery choices

Each suggestion sends its label as a message. Try both options and compare the delivery times returned by the tool. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Delivery estimates", suggestions=["Standard", "Express"])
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

Select **Express**. The result should be 1–2 business days. Open **Activity** to see the tool call and its progress label.

## Before deployment

Keep tool details disabled unless a reviewed redaction function strips private fields. If your shipping service is remote, add a timeout and handle unknown services explicitly.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Select Express to see 1–2 business days.
2. Type standard with a trailing space. Normalization should match the Standard suggestion.
3. Type overnight. Check the list of supported services before adding a new dictionary entry.
