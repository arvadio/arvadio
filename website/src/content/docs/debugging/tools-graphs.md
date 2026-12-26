---
title: "Tool and graph failures"
description: "Locate a graph failure without running a side-effecting tool twice."
---
Locate a graph failure without running a side-effecting tool twice.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    if state["messages"][-1].content == "fail":
        raise TimeoutError("Read failed")
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, debug=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **fail**. Check the failing step. In a new chat send **hello** and expect **Question 1**.

## How it works

A failed node can leave an input checkpoint even though no assistant answer was emitted. A provider tool request, tool execution and tool result are distinct events. Check the last successful event before deciding to resume.

## If it fails

A timeout after a write has an unknown outcome. Query the external service using the operation ID first. Resume a paused graph with the original thread instead of sending another copy of the prompt.

## Next steps

[Graph recovery](/langgraph/recovery/) · [Approvals](/workflows/)
