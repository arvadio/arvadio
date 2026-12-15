---
title: Streaming and approvals
---
Arvadio passes the selected thread ID in both the graph configuration and metadata. Use a messages reducer and checkpointer for multi-turn context. The engine consumes messages, custom events and final values. The final checkpoint supplies the saved transcript.

## Request approval before a side effect

```python
from langgraph.types import interrupt

def review(state):
    decision = interrupt({"question": "Publish this draft?", "choices": ["Approve", "Reject"]})
    return {"messages": [("assistant", f"Decision: {decision}")]}
```

Add this node to your graph before publishing. Compile with a checkpointer. The client renders the choices and resumes the same thread with the selected answer. Use a question with `"format": "json"` for structured responses. Nodes can restart when resumed. Keep side effects idempotent.

## Choose the visible output

Set `stream_nodes=["chat"]` to restrict live tokens to your public node. This filter does not redact the saved graph state. For a custom schema, provide `input_mapper(prompt)` returning a state dictionary and `history_mapper(state)` returning ordered pairs of role and text. Roles must be `user` or `assistant`.

Tool details stay hidden by default. Enabling `show_tool_details` requires a `redact(text)` function. Keep sensitive inputs out of user-facing labels.
