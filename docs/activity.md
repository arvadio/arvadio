# Show tool and agent activity

Ordinary chat turns finish with the answer and a copy action. An expandable activity view appears for tool runs, named agents and custom progress. Tools inherit the callback hierarchy when the workflow propagates its run configuration. Parallel calls have separate statuses.

## Name agents

Map graph node names to labels with `agent_names={"research": "Research", "review": "Editor"}`. Unmapped nodes keep their technical names in the detailed timeline. The label Thinking indicates that a worker is active.

## Report progress from a graph node

For a long-running search, emit a short public status inside the node. This is optional. Tool and model callbacks still work without it.

```python title="A node in main.py"
from langgraph.config import get_stream_writer

def count_draft(state):
    writer = get_stream_writer()
    writer({"type": "status", "message": "Checking draft length"})
    size = len(state["messages"][-1].text.split())
    return {"messages": [("assistant", f"Your draft contains {size} words.")]}
```

## Inspect tools safely

Tool arguments and results are hidden by default. Enabling show_tool_details requires a redact function returning safe display text. Prefer an allowlist. Progress, labels and final messages are separate public channels. Never send credentials, system instructions or private reasoning through them.
