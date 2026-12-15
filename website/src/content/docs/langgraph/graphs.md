---
title: "State graphs and messages"
description: "Compile a workflow with a messages reducer and keep the conversation across turns."
---
Compile a workflow with a messages reducer and keep the conversation across turns.

## Run the example

Send two messages in one thread. You should see **Turn 1** followed by **Turn 2**. Start a new chat and the count starts again.

```python title="app.py"
import arvadio
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

def reply(state):
    count = sum(m.type == "human" for m in state["messages"])
    return {"messages": [("assistant", f"Turn {count}")]}

builder = StateGraph(MessagesState)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, title="Turn counter")
```

## Trace the state update

1. Arvadio sends a HumanMessage under the current thread ID.
2. The MessagesState reducer appends it to the checkpointed messages.
3. The reply node returns only its new assistant message.
4. Arvadio reads the final checkpoint and renders the visible conversation.

Return a state update from a node. Returning the full history with new IDs can duplicate earlier messages. Without a checkpointer, each invocation starts independently even when the browser shows previous turns.

## Next steps

[Custom state](/langgraph/state/) · [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
