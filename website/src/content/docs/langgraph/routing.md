---
title: "Parallel checks and routing"
description: Run parallel validation nodes in LangGraph and combine their findings into one product listing review.
---
Check a product listing for two independent requirements. Parallel nodes evaluate length and delivery information. A join node collects both findings before deciding whether a listing needs edits.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from langgraph.graph import START, MessagesState, StateGraph

class Listing(MessagesState):
    length_ok: bool
    delivery_ok: bool

def report(state):
    issues = []
    if not state["length_ok"]:
        issues.append("Shorten the description to 160 characters.")
    if not state["delivery_ok"]:
        issues.append("Add shipping details.")
    return {"messages": [("assistant", " ".join(issues) or "Ready for review.")]}

graph = StateGraph(Listing)
graph.add_node("length", lambda s: {"length_ok": len(s["messages"][-1].text) <= 160})
graph.add_node("delivery", lambda s: {"delivery_ok": "shipping" in s["messages"][-1].text.lower()})
graph.add_node("report", report)
graph.add_edge(START, "length")
graph.add_edge(START, "delivery")
graph.add_edge(["length", "delivery"], "report")
app = graph.compile()
```



## 2. Label the parallel checks

Map `length` and `delivery` to descriptions that explain which parts of the listing each branch checks. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Listing review", agent_names={
    "length": "Description length", "delivery": "Shipping details"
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

Enter `Canvas tote bag`. Add `Free shipping` and compare the results. Open Activity to inspect each check.

## Before deployment

Each parallel node writes a different key. When several branches write the same field, use a reducer. To run just one branch, use conditional edges. The keyword check is an example policy and should be replaced by validation of actual delivery terms.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send “Free shipping”. Both checks pass.
2. Send “Blue cotton shirt”. The text is short but lacks shipping details.
3. Send a listing longer than 160 characters that includes shipping. Only the length check should fail.
