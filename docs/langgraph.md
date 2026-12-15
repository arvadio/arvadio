# LangGraph integration

Pass the compiled graph directly. Claris keeps its saver, nodes, tools and callbacks. The default adapter sends a HumanMessage under messages and reads public human and assistant messages from the latest root state. A new chat gets a new configurable.thread_id. Switching chats restores the previous ID.

## Stream only the final node

A graph may call several models while planning and answering. If your final response comes from a node named chat, use its exact graph name.

```python title="ui.py"
from main import app
import claris

claris.serve(
    agent=app,
    stream_nodes=["chat"],
    agent_names={"search": "Research", "chat": "Writer"},
)
```

Claris reads the langgraph_node field from the v2 messages stream. The node filter applies to live tokens. The completed transcript comes from state, so keep private intermediate results out of messages or supply a history mapper. Tag internal model calls nostream to exclude their tokens at the source. See [LangGraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming).

## Map a custom schema

A ticket service may store two parallel lists named requests and results. Map one new question into an update and project the current state into display rows. The graph must append those list updates using its reducers.

```python title="ui.py"
import claris
from main import app

def to_state(question):
    return {"requests": [question]}

def to_chat(state):
    rows = []
    answers = state.get("results", [])
    for i, question in enumerate(state.get("requests", [])):
        rows.append(("user", question))
        if i < len(answers):
            rows.append(("assistant", answers[i]))
    return rows

claris.serve(
    agent=app,
    input_mapper=to_state,
    history_mapper=to_chat,
    stream=False,
)
```

The input mapper runs on fresh prompts only. The history mapper must tolerate empty state and unanswered turns. Roles are user and assistant. Keep these functions free of side effects.

## Async databases

In-memory graphs use astream. The default durable path uses get_state and stream with a thread-safe connection. For an async-only saver, construct the connection, saver and graph on a persistent background event loop. Export both app and loop and pass `async_loop=loop` to serve. The worker uses aget_state and astream on that loop. Its lifetime must cover the server session. Calling asyncio.run once to build the graph closes the loop too early.

## Regenerate a response

Enable allow_regenerate only for repeatable final nodes. Claris inspects the parent checkpoint. A replay needs one pending node, no waiting interrupt, a final human message and a visible history matching the transcript before the last response. The worker continues with None on that checkpoint ID. The original branch remains in the saver. Custom mappers and stateless graphs cannot use this feature.

Read [persistence](https://docs.langchain.com/oss/python/langgraph/persistence) for saver semantics and [recovery](recovery.md) for user-facing continuation rules.
