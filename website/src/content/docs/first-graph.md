---
title: Your first LangGraph app
description: Follow one message from START to END and return a reply.
---
Build a greeting in a new folder with [Arvadio installed](/installation/). This example works offline. A graph lets you choose which function runs next.

## 1. Draw the route

`START → greet → END`

**State** is the information the graph carries. **Nodes** are functions that read and update it. **Edges** connect those functions. Here the state contains a list of messages and there is just one node.

```python title="main.py"
from langchain_core.messages import AIMessage
from langgraph.graph import START, END, MessagesState, StateGraph

def greet(state: MessagesState):
    name = state["messages"][-1].content
    return {"messages": [AIMessage(content=f"Hello, {name}!")]}

builder = StateGraph(MessagesState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"messages": [("user", "Asha")]})
    print(result["messages"][-1].content)
```

Run `uv run python main.py`. Expect `Hello, Asha!`. The index `-1` selects the latest message. `MessagesState` merges the returned reply into the conversation. `compile()` turns the drawing into something you can run.

## 2. Send a message from the browser

```python title="app.py"
import arvadio
from main import graph

arvadio.serve(graph, title="Welcome", placeholder="Enter your name")
```

Run `uv run arvadio run app.py --no-share` (pip users can run `arvadio run app.py --no-share`). Enter `Mina`. Arvadio supplies the user message and displays `Hello, Mina!`.

## 3. Try a small change

Replace `Hello` with `Welcome` in the node, restart and try again. The interface stays the same. For a graph that remembers earlier turns, add a [checkpointer](/memory/savers/). For a graph that picks between paths, see [routing](/langgraph/routing/) and the [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart).
