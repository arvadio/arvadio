---
title: "Streaming and recovery"
description: Stream only the final LangGraph response in Arvadio and keep intermediate workflow messages out of chat.
---
Turn a technical incident timeline into a customer update. Show only tokens from the final writing node while retaining earlier updates in the current thread.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.messages import SystemMessage

def write(state):
    instruction = SystemMessage(content="Summarize known impact and next steps. Do not invent an ETA.")
    return {"messages": [model.invoke([instruction, *state["messages"]])]}

builder = StateGraph(MessagesState)
builder.add_node("write", write)
builder.add_edge(START, "write")
app = builder.compile(checkpointer=InMemorySaver())
```



## 2. Stream the customer update

Set `stream_nodes` to the name of the node that writes the public reply. If your graph calls it `compose`, replace `write` below. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import app

arvadio.serve(app, title="Incident updates", stream=True, stream_nodes=["write"])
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

Send `09:10 checkout errors increased. 09:18 rollback started.` Reload the tab during a long response. The client reconnects to the active run and reads the saved transcript at completion.

## Before deployment

Use a provider with token streaming. For a provider that only sends a final message, the UI displays a waiting indicator. Disable buffering for `/api/events` on reverse proxies. Stop requests are cooperative and a blocking tool may finish first. A model output limit is different from a dropped connection. See [diagnostics](/errors/).

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Ask for a one-line answer to measure the delay before the first text.
2. Ask for a numbered list of ten items. Check the last number after the stream finishes.
3. Stop a long answer and send a new message. Check whether the underlying provider also stops generating.

## Debug the boundary that stopped moving

Use the [offline three-chunk generator](/runtime/) to isolate transport from the provider. If its phrases arrive separately, compare the provider stream with the graph's messages events. If the graph produces deltas but the interface only shows the final reply, check stream_nodes, nostream tags, output mapping and proxy buffering in that order. A callable returning one string has no earlier chunk to publish.

A saved graph can show an answer that differs from its live draft. Live text uses eligible assistant chunks. The final transcript uses the saved snapshot and the history mapper. Filtering a node out of live streaming alone does not remove it from state. To hide intermediate model reasoning from chat, store approved display messages separately and expose those through a history mapper.
