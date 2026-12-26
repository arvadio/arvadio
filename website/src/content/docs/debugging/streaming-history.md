---
title: "Streaming and history failures"
description: "Compare terminal and browser answers using the same input history and observe where output diverges."
---
Compare terminal and browser answers using the same input history and observe where output diverges.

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
arvadio.serve(app, history="browser", stream=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Hello**, then **What changed?** in the same chat. Expect **Question 2**. Start a new chat and send only **What changed?**. Expect **Question 1**. Same final input, different state.

## How it works

A terminal loop with a hardcoded thread ID may carry a greeting or earlier instructions. Browser conversations can use different IDs. For parity use isolated copies of one checkpoint, the same model settings and identical messages in order. Record the native chunks, graph final value, SSE events and browser text independently.

## If it fails

If the final state is complete but the browser text is short, inspect SSE reconnects and proxy buffering. If the model stopped early, inspect its finish reason. Preserve the original credentials and prompts privately. Never assume an unexpected answer proves injection.

## Next steps

[Streaming](/streaming/) · [SQLite history](/chat-history/)
