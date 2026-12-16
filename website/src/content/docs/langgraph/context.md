---
title: "Runtime context"
description: Pass a return policy to LangGraph through runtime context and connect the workflow to Arvadio.
---
Supply the business policy for one deployment without asking the model or customer to choose a return window.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from dataclasses import dataclass
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.runtime import Runtime

@dataclass(frozen=True)
class Policy:
    days: int

def check(state: MessagesState, runtime: Runtime[Policy]):
    value = state["messages"][-1].text.strip()
    if not value.isdecimal() or len(value) > 4:
        result = "Enter the number of days since delivery."
    else:
        result = "Within the return window." if int(value) <= runtime.context.days else "Review required."
    return {"messages": [("assistant", result)]}

graph = StateGraph(MessagesState, context_schema=Policy)
graph.add_node("check", check)
graph.add_edge(START, "check")
app = graph.compile()
```



## 2. Choose a return window

Pass the policy as `context`. Try changing `days=30` to `days=14`, restarting the app and sending `20` to see the effect. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app, Policy

arvadio.serve(app, context=Policy(days=30), title="Return window",
              placeholder="Days since delivery")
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

Enter `30` and `31` to check both sides of the policy boundary.

## Before deployment

The same context is shared across turns and users. Keep it immutable. Resolve user identity and permissions separately. Verify actual order dates before approving a return.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send 31 under a 30-day policy. Expect review.
2. Send 30 to test whether the cutoff includes the final day.
3. Change the policy to 14 days, restart and send 20. The decision should change without editing the node.
