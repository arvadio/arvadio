---
title: "Streaming"
description: Stream only the final LangGraph response in Arvadio and keep intermediate workflow messages out of chat.
---
`stream=True` publishes eligible assistant text progressively. Use `stream=False` to wait for a completed answer. Neither option changes what an upstream model can produce.

## Start without a provider

Save this as `progress.py`. Run `arvadio run progress.py --no-share` and send **orders**.

```python
import time
import arvadio

def check(service):
    yield f"Checking {service}…\n\n"
    time.sleep(1)  # Stand-in for an external status request.
    yield "All systems operational."

arvadio.serve(check, stream=True)
```

Expect **Checking orders…** before the final status. Set `stream=False`, restart and compare. In a real project replace the pause with the lookup. Do not split a completed response into characters.

| Parameter | Default | Behavior |
|---|---|---|
| `stream: bool` | `True` | Controls progressive publication to the client. |
| `stream_nodes: list[str] or None` | `None` | For a graph, restrict live text to named nodes, for example `["write"]`. It does not remove messages from checkpoints. |

A provider can emit tokens while a graph node calls `model.invoke()` if its LangChain integration supports the streaming callback path. [LangGraph message events](https://docs.langchain.com/oss/python/langgraph/streaming) carry chunks and metadata. The graph selects its stream modes, the provider supplies available content and Arvadio controls what reaches the browser. A single complete result offers no intermediate text.

### Apply it to an incident workflow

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

<span id="native-delivery-on-the-development-branch"></span>

## Native delivery

A compiled graph runs once. Arvadio requests LangGraph v2 message, state and custom events together. The SQLite path iterates `graph.stream()`. The async path uses `graph.astream()` on the configured event loop or a worker loop where supported. In a streaming LangGraph run, a node can call `llm.invoke(state["messages"])` and still produce message chunks if the model supports streaming and callback propagation. A provider returning one completed message gives the UI one update.

Each public text fragment comes from the framework. Arvadio checks `stream_nodes` and the `nostream` tag, keeps display tool arguments out of the text and reports tool activity separately. Reasoning blocks stay out of public reply text. A custom progress event can update Activity while an external tool is running. If your graph uses several agents, select the public writer and map the final history to the same public outputs.

### From model to browser

1. The run endpoint admits the request and returns an execution ID. The client opens `/api/events` with the chat and execution IDs.
2. For a connected client on the same server, the worker publishes each available text delta to a local feed before submitting a storage snapshot. The feed is scoped to the authenticated owner, chat and execution. The browser can paint plain text while Markdown formatting loads. Several deltas may arrive within one browser paint.
3. The writer keeps at most one outstanding snapshot and one latest cumulative draft per execution. It flushes pending text before committing the terminal status, including on cancellation and exceptions. The graph's own checkpointer and callbacks can still add latency.
4. Treat SSE IDs as opaque. Reconnect using Last-Event-ID. Apply `delta` by appending and `replace` by replacing the draft. A slow consumer can receive a complete replacement after falling behind the 256-event live window. When the run finishes, load the authoritative transcript. Never rerun the agent to recover a broken stream.
5. A different replica reads the durable log. It can deliver grouped updates and has a separate replay cursor. Cloudflare Quick Tunnel clients poll for snapshots because that service does not support SSE. Use a direct connection or an SSE-capable reverse proxy to measure native delivery. The supplied Nginx configuration disables response buffering.

### Plain Python and other SDKs

```python
import arvadio

def progress(question):
    yield "Checking available records…\n\n"
    yield lookup_records(question)  # your existing function returning text

arvadio.serve(progress, stream=True)
```

A generator can send a first update before a slow lookup. A function returning one string, a structured `output_mapper` or a non-streaming SDK call finishes before text is available. Arvadio does not animate a finished string into fake tokens.

The [SDK adapter guide](/compatibility/) distinguishes final-output adapters from native text streams. Verify that all emitted text can be shown to the user before enabling streaming for a tool-using agent.

## Locate a slow first response

In Arvadio 0.11.1, run locally with `arvadio run app.py --no-share --debug`. Open the Inspector for a finished streaming turn and find **STREAM**. The server measures elapsed time from execution start to the first and last nonempty visible text updates, the longest gap between them, and character and chunk counts. A chunk can contain many tokens. No visible text is possible for a tool-only turn. A single chunk has no inter-chunk gap.

Compare the server timings with the first text event in the browser network panel and a browser performance recording. If the first server update is late, check retrieval and model startup. If updates arrive together in the browser, compare a direct connection with your proxy and check buffering. If the browser receives events early but paints late, inspect main-thread work. Server timing alone cannot measure provider generation or browser paint.

The stream trace stores counts and timing without copies of the prompt or reply. A burst can share one browser connection wake-up. The server retains up to 256 recent live frames per execution and sends a cumulative replacement to a reader that falls behind that window.
