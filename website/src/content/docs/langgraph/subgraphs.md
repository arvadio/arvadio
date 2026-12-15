---
title: "Nested graphs"
description: "Use a compiled child graph as a node in a larger conversation."
---
Use a compiled child graph as a node in a larger conversation.

## Run the example

Send `hello world`. The child returns **Hello world** and the parent saves it.

```python title="app.py"
import arvadio
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

def edit(state):
    text = state["messages"][-1].text.strip()
    return {"messages": [("assistant", text.capitalize())]}

child = StateGraph(MessagesState)
child.add_node("edit", edit)
child.add_edge(START, "edit")

parent = StateGraph(MessagesState)
parent.add_node("editor", child.compile())
parent.add_edge(START, "editor")
app = parent.compile(checkpointer=InMemorySaver())
arvadio.serve(app, agent_names={"editor": "Editor"}, stream_nodes=["edit"])
```

## Decide what crosses the boundary

This child shares the messages channel with the parent. A child with private state should be invoked inside a wrapper node that copies only public fields into the parent. The parent checkpointer supplies persistence to nested execution.

stream_nodes matches the emitting node name. It limits live tokens only. Keep private content out of the public transcript as well.

## Next steps

[LangGraph subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) · [Streaming](/streaming/)
