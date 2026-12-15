---
title: "Runtime context"
description: "Pass server-defined configuration into a node without storing it in conversation messages."
---
Pass server-defined configuration into a node without storing it in conversation messages.

## Run the example

Send any greeting. You should see **Bonjour**. Change the language to en and restart to see **Hello**.

```python title="app.py"
from dataclasses import dataclass
import arvadio
from langgraph.graph import START, StateGraph, MessagesState
from langgraph.runtime import Runtime

@dataclass(frozen=True)
class Preferences:
    language: str

def greet(state: MessagesState, runtime: Runtime[Preferences]):
    greeting = "Bonjour" if runtime.context.language == "fr" else "Hello"
    return {"messages": [("assistant", greeting)]}

graph = StateGraph(MessagesState, context_schema=Preferences)
graph.add_node("greet", greet)
graph.add_edge(START, "greet")
arvadio.serve(graph.compile(), context=Preferences(language="fr"))
```

## Choose between state and context

State changes as nodes return updates. Context is supplied by your application for each run, including a resumed run. Arvadio reuses the configured context across threads. Keep it immutable and never use this shared value as proof of an individual browser’s identity.

The same option works with a LangChain agent compiled with a matching context_schema.

## Next steps

[LangGraph runtime context](https://docs.langchain.com/oss/python/langgraph/graph-api#runtime-context) · [Deployment](/deployment/)
