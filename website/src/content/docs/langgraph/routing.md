---
title: "Routing and parallel branches"
description: "Run independent nodes in parallel, then join their outputs in one response."
---
Run independent nodes in parallel, then join their outputs in one response.

## Run the example

Send `hello world`. Expect **2 words · 11 characters**. Open Activity to see the supervisor and each branch.

```python title="app.py"
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


class Draft(MessagesState):
    chars: int
    words: int


def build():
    graph = StateGraph(Draft)
    graph.add_node("supervisor", lambda s: {})
    graph.add_edge(START, "supervisor")
    graph.add_node("length", lambda s: {"chars": len(s["messages"][-1].text)})
    graph.add_node("editor", lambda s: {"words": len(s["messages"][-1].text.split())})
    graph.add_node(
        "report",
        lambda s: {
            "messages": [("assistant", f"{s['words']} words · {s['chars']} characters")]
        },
    )
    for node in ("length", "editor"):
        graph.add_edge("supervisor", node)
    graph.add_edge(["length", "editor"], "report")
    return graph.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    arvadio.serve(
        agent=build(),
        agent_names={
            "supervisor": "Supervisor",
            "length": "Typesetter",
            "editor": "Editor",
        },
    )
```

## Choose branches dynamically

The list passed to add_edge makes report wait for both nodes. Each branch writes a different field. For multiple writers updating one field, define a reducer on that field.

To choose exactly one route instead, use conditional edges in a separate graph. The chosen node must produce a complete reply without waiting for the skipped branch.

```python
def route(state):
    return "long" if len(state["messages"][-1].text) > 200 else "short"

graph.add_conditional_edges(START, route, {"long": "summarize", "short": "reply"})
```

## Next steps

[Nested graphs](/langgraph/subgraphs/) · [LangGraph workflows](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
