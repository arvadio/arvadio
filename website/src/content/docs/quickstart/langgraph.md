---
title: "Quickstart with LangGraph"
description: "Watch a compiled graph remember earlier turns without sending messages to a provider."
---
Watch a compiled graph remember earlier turns without sending messages to a provider.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, threads=True, history="browser")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Hello** twice. Expect **Question 1**, then **Question 2**. Open a new chat and send it again. Expect **Question 1**.

## How it works

Arvadio calls the compiled graph with a human message and a thread ID. LangGraph retrieves the checkpoint for that ID. The MessagesState reducer appends each new message. Returning only the new assistant message keeps the update small. The node produces a complete message in one step.

## If it fails

If the count keeps restarting, check that you reuse one compiled graph and one saver. Restarting Python clears InMemorySaver. For an existing SQLite graph, keep its original saver.

## Next steps

[Connect SQLite](/chat-history/) · [Stream one node](/streaming/) · [Use a model in the graph](/first-graph/)
