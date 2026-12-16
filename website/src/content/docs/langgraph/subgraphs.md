---
title: "Nested graphs"
description: Reuse a LangGraph subgraph for compliance checks and control which messages reach the chat interface.
---
Reuse a compliance check across support workflows. The child inspects a draft and the parent retains the conversation.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

def review(state):
    draft = state["messages"][-1].text.lower()
    result = "Verify this promise." if "guaranteed" in draft else "No guarantee detected."
    return {"messages": [("assistant", result)]}

child = StateGraph(MessagesState)
child.add_node("review", review)
child.add_edge(START, "review")

parent = StateGraph(MessagesState)
parent.add_node("policy", child.compile())
parent.add_edge(START, "policy")
app = parent.compile(checkpointer=InMemorySaver())
```



## 2. Show the policy check

Pass the parent graph to Arvadio. Label its `policy` node so someone reading the review can identify the nested check. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Draft review", agent_names={"policy": "Policy check"})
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

Submit `Guaranteed next-day delivery`. Expect a review request and a policy check in Activity.

## Before deployment

Use a wrapper node when the child should keep its state private. Copy only approved output fields to the parent. Add tests for each policy before using results in a real approval process.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Submit “Delivery guaranteed”. The child should flag the promise.
2. Submit “Expected delivery on Friday”. The keyword check should pass.
3. Submit “Delivery is not guaranteed”. The false positive shows why keyword matching needs human review.
