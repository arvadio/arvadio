---
title: "Use UI inside LangGraph"
description: "Bind display tools at the model call inside an existing graph and keep a single model invocation."
---
Bind display tools at the model call inside an existing graph and keep a single model invocation.

## Try it locally

If you have a tool-capable model called `llm` in `main.py`, keep it. Otherwise install `arvadio`, `langchain` and your [provider package](/providers/). Configure its credentials and set `CHAT_MODEL` to the provider and model ID, for example `openai:gpt-4.1-mini`. Model requests can incur charges.

```python title="main.py"
import os
from langchain.chat_models import init_chat_model

llm = init_chat_model(os.environ["CHAT_MODEL"])
```

Save the launcher alongside it.

```python title="app.py"
from main import llm
import arvadio
from langgraph.graph import START, MessagesState, StateGraph

model = arvadio.ui(llm)

def respond(state):
    return {"messages": [model.invoke(state["messages"])]}

graph = StateGraph(MessagesState)
graph.add_node("reply", respond)
graph.add_edge(START, "reply")
app = graph.compile()
arvadio.serve(app, generative_ui="components")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Ask for **a bar chart of Monday 2 and Tuesday 5**. Verify the labels and values. Check your model trace for a single invocation.

## How it works

The graph owns the model call. The wrapper can use the active display configuration at invocation time. Return the whole AIMessage so metadata survives the graph reducer. Extracting only content can discard a tool-only reply. To permit generated previews change the serve mode to `"full"`.

## If it fails

If a business ToolNode tries to execute a display call, separate the two kinds of call before routing. Preserve business calls and their matching results. Do not execute the entire graph again to obtain a view.

## Next steps

[Tool definitions](/generative-ui/custom-tools/) · [Diagnose a missing view](/generative-ui/debugging/)
